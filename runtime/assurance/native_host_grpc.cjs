// Bounded capability probe for the Codex 0.173.0 CodeModeHost service.
// The host is digest-checked by the Python caller. This client uses only
// stdio, two fixed JavaScript cells and one fixed diagnostic callback.
'use strict';

const { spawn } = require('node:child_process');
const { writeFileSync } = require('node:fs');
const { connect } = require('node:http2');
const { Duplex } = require('node:stream');
const { TextDecoder } = require('node:util');

const SERVICE = '/codex.code_mode.v1.CodeModeHost/';
const FRAME_LIMIT = 65536;
const UTF8 = new TextDecoder('utf-8', { fatal: true });
const EMPTY = Buffer.alloc(0);

function requireCondition(condition, code = 'CODE_MODE_HOST_INVALID_FRAME') {
  if (!condition) throw new Error(code);
}

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  // A stream can close before the phase that awaits this promise.
  promise.catch(() => {});
  return { promise, resolve, reject };
}

// This probe uses only the protobuf varint and length-delimited wire types.
// Codex's schema is codex-rs/code-mode-protocol/src/grpc/codex.code_mode.v1.proto.
function varint(value) {
  const bytes = [];
  while (value >= 128) {
    bytes.push((value % 128) + 128);
    value = Math.floor(value / 128);
  }
  bytes.push(value);
  return Buffer.from(bytes);
}

function bytes(field, value) {
  const data = Buffer.from(value);
  return Buffer.concat([varint(field * 8 + 2), varint(data.length), data]);
}

function integer(field, value) {
  return Buffer.concat([varint(field * 8), varint(value)]);
}

function fields(data) {
  let cursor = 0;
  function number() {
    let value = 0n;
    for (let shift = 0n; shift <= 63n; shift += 7n) {
      requireCondition(cursor < data.length);
      const byte = data[cursor++];
      requireCondition(shift !== 63n || byte <= 1);
      value |= BigInt(byte & 127) << shift;
      if (byte < 128) return value;
    }
    throw new Error('CODE_MODE_HOST_INVALID_FRAME');
  }

  const result = new Map();
  while (cursor < data.length) {
    const tag = number();
    const field = Number(tag >> 3n);
    requireCondition(field > 0 && field < 2 ** 29 && !result.has(field));
    switch (Number(tag & 7n)) {
      case 0:
        result.set(field, number());
        break;
      case 2: {
        const length = number();
        requireCondition(length <= BigInt(data.length - cursor));
        const end = cursor + Number(length);
        result.set(field, data.subarray(cursor, end));
        cursor = end;
        break;
      }
      default:
        throw new Error('CODE_MODE_HOST_INVALID_FRAME');
    }
  }
  return result;
}

function message(values, field) {
  const value = values.get(field);
  requireCondition(Buffer.isBuffer(value));
  return fields(value);
}

function string(values, field) {
  const value = values.get(field);
  requireCondition(Buffer.isBuffer(value));
  return UTF8.decode(value);
}

function rpc(client, method, payload, onMessage = (response) => requireCondition(response.size === 0)) {
  const ready = deferred();
  const done = deferred();
  const stream = client.request({
    ':method': 'POST',
    ':path': SERVICE + method,
    'content-type': 'application/grpc',
    te: 'trailers',
  });
  let pending = EMPTY;
  let count = 0;
  let status;
  let ended = false;
  function reject(error) {
    ready.reject(error);
    done.reject(error);
  }
  stream.once('response', (headers) => {
    if (headers[':status'] !== 200 || headers['content-type'] !== 'application/grpc') {
      stream.destroy(new Error('CODE_MODE_HOST_PROTOCOL_FAILED'));
      return;
    }
    status = headers['grpc-status'];
    if (status === undefined || status === '0') ready.resolve();
  });
  stream.once('trailers', (headers) => { status = headers['grpc-status']; });
  stream.on('data', (chunk) => {
    try {
      requireCondition(pending.length + chunk.length <= FRAME_LIMIT + 5, 'CODE_MODE_HOST_FRAME_LIMIT');
      pending = Buffer.concat([pending, chunk]);
      while (pending.length >= 5) {
        requireCondition(pending[0] === 0);
        const length = pending.readUInt32BE(1);
        requireCondition(length <= FRAME_LIMIT && count < 16, 'CODE_MODE_HOST_FRAME_LIMIT');
        if (pending.length < length + 5) return;
        count += 1;
        onMessage(fields(pending.subarray(5, 5 + length)));
        pending = pending.subarray(5 + length);
      }
    } catch (error) {
      stream.destroy(error);
    }
  });
  stream.once('error', reject);
  stream.once('close', () => {
    if (!ended) reject(new Error('CODE_MODE_HOST_PROTOCOL_FAILED'));
  });
  stream.once('end', () => {
    ended = true;
    if (status === '0' && pending.length === 0) done.resolve(count);
    else reject(new Error('CODE_MODE_HOST_OPERATION_FAILED'));
  });
  const header = Buffer.alloc(5);
  header.writeUInt32BE(payload.length, 1);
  stream.end(Buffer.concat([header, payload]));
  return { ready: ready.promise, done: done.promise };
}

async function execute(client, session, execution, source, expected, tool) {
  const payload = [bytes(1, session), bytes(2, execution), bytes(3, execution), bytes(4, source)];
  if (tool) payload.push(bytes(5, tool));
  let cell;
  let finished = false;
  const { done } = rpc(client, 'Execute', Buffer.concat(payload), (event) => {
    if (!cell) {
      const start = message(event, 1);
      requireCondition(event.size === 1 && string(start, 1) === execution);
      cell = string(start, 2);
      requireCondition(cell.length > 0);
      return;
    }
    const outcome = message(event, 2);
    requireCondition(!finished && event.size === 1 && string(outcome, 1) === cell);
    requireCondition(!outcome.has(3) && !outcome.has(4) && message(outcome, 5).size === 0,
      'CODE_MODE_HOST_EXECUTION_FAILED');
    const content = message(outcome, 2);
    requireCondition(string(message(content, 1), 1) === expected, 'CODE_MODE_HOST_EVALUATION_FAILED');
    finished = true;
  });
  requireCondition(await done === 2 && finished, 'CODE_MODE_HOST_EXECUTION_FAILED');
  return cell;
}

async function verifySession(client, abort) {
  let closing = false;
  let opened = false;
  const open = deferred();
  const lease = rpc(client, 'OpenSession', EMPTY, (event) => {
    requireCondition(event.size === 1);
    if (!opened) {
      opened = true;
      open.resolve(string(message(event, 1), 1));
    } else {
      requireCondition(event.has(5)); // CellClosed
    }
  });
  function requireOpen({ done }) {
    done.then(() => {
      if (!closing) abort.reject(new Error('CODE_MODE_HOST_SESSION_FAILED'));
    }, abort.reject);
  }
  requireOpen(lease);
  const session = await open.promise;
  requireCondition(session.length > 0, 'CODE_MODE_HOST_SESSION_FAILED');
  await execute(client, session, 'cek-eval', 'text(6 * 7);', '42');

  const execution = 'cek-delegate';
  const name = 'cek_probe';
  const tool = Buffer.concat([
    bytes(1, name), bytes(2, bytes(1, name)), bytes(3, 'Write one fixed diagnostic canary'),
    integer(4, 1), bytes(5, '{"type":"object"}'),
  ]);
  let callback;
  const subscription = rpc(client, 'SubscribeToToolCalls', bytes(1, session), (call) => {
    const toolName = message(call, 6);
    const input = JSON.parse(string(call, 8));
    requireCondition(!callback && string(call, 1) === session && string(call, 2) === execution
      && toolName.size === 1 && string(toolName, 1) === name && call.get(7) === 1n
      && call.get(9) === 1n && input && Object.keys(input).length === 1 && input.value === 42,
      'CODE_MODE_HOST_FOREIGN_DELEGATE');
    const cell = string(call, 3);
    const invocation = string(call, 4);
    requireCondition(cell.length > 0 && invocation.length > 0, 'CODE_MODE_HOST_FOREIGN_DELEGATE');
    writeFileSync('canary.txt', 'CEK_CODE_MODE_CAPABILITY_OK\n', { flag: 'wx' });
    const reply = Buffer.concat([bytes(1, session), bytes(2, invocation), bytes(3, bytes(1, '"CEK_HOST_TOOL_OK"'))]);
    callback = { cell, done: rpc(client, 'CompleteToolCall', reply).done };
    callback.done.catch(abort.reject);
  });
  requireOpen(subscription);
  await subscription.ready;
  const cell = await execute(client, session, execution, 'text(await tools.cek_probe({value: 42}));', 'CEK_HOST_TOOL_OK', tool);
  requireCondition(callback && callback.cell === cell && await callback.done === 1, 'CODE_MODE_HOST_TOOL_FAILED');

  closing = true;
  const close = rpc(client, 'CloseSession', bytes(1, session));
  requireCondition(await close.done === 1, 'CODE_MODE_HOST_SHUTDOWN_FAILED');
  await Promise.all([subscription.done, lease.done]);
}

async function main() {
  const [, , host, milliseconds] = process.argv;
  requireCondition(Number(process.versions.node.split('.')[0]) >= 22, 'CODE_MODE_HOST_NODE_UNSUPPORTED');
  const timeout = Number(milliseconds);
  requireCondition(Number.isInteger(timeout) && timeout > 0 && timeout <= 30000, 'CODE_MODE_HOST_INVALID_TIMEOUT');
  const abort = deferred();
  const child = spawn(host, ['--listen', 'grpc+stdio://'], {
    windowsHide: true,
    stdio: ['pipe', 'pipe', 'ignore'],
  });
  child.once('error', () => abort.reject(new Error('CODE_MODE_HOST_START_FAILED')));
  const exited = new Promise((resolve) => child.once('close', resolve));
  const transport = Duplex.from({ readable: child.stdout, writable: child.stdin });
  const client = connect('http://localhost', { createConnection: () => transport });
  client.on('error', abort.reject);
  const timer = setTimeout(() => abort.reject(new Error('CODE_MODE_HOST_TIMEOUT')), timeout);
  try {
    await Promise.race([verifySession(client, abort), abort.promise]);
    client.close();
    requireCondition(await Promise.race([exited, abort.promise]) === 0, 'CODE_MODE_HOST_EXIT_FAILED');
    process.stdout.write('PASS\n');
  } finally {
    clearTimeout(timer);
    client.destroy();
    if (child.exitCode === null && child.signalCode === null) child.kill();
    await exited;
  }
}

main().catch((error) => {
  const code = /^CODE_MODE_HOST_[A-Z_]+$/.test(error.message) ? error.message : 'CODE_MODE_HOST_PROTOCOL_FAILED';
  process.stderr.write(code + '\n');
  process.exitCode = 1;
});
