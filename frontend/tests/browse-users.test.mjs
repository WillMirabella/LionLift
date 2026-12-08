import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BROWSE_NETWORK_ERROR, buildBrowseUrl, fetchBrowseUsers, fetchBrowseSelf, sortByMilesAway } from '../services/browse-users.ts';

import { defaultBrowseOptions as defaults, validGraduationYear } from '../services/browse-options.ts';
import { NETWORK_ERROR, SERVER_ERROR, readJson } from '../services/api-errors.ts';

test('builds API parameters and clears them for Reset', () => {
  const url = new URL(buildBrowseUrl('http://localhost:5000/', {
    sort: '-grad_year', role: 'driver', gender: 'female', graduationYear: '2027',
  }));
  assert.equal(url.searchParams.get('gender'), 'female');
  assert.equal(url.pathname, '/api/users/');
  assert.equal(url.searchParams.get('sort'), '-grad_year');
  assert.equal(url.searchParams.get('role'), 'driver');
  assert.equal(url.searchParams.get('grad_year'), '2027');
  assert.equal(buildBrowseUrl('http://localhost:5000/', defaults), 'http://localhost:5000/api/users/');
});

test('handles results, empty lists, failures, and cancellation', async t => {
  const originalUrl = process.env.EXPO_PUBLIC_API_URL;
  t.after(() => {
    if (originalUrl === undefined) delete process.env.EXPO_PUBLIC_API_URL;
    else process.env.EXPO_PUBLIC_API_URL = originalUrl;
  });
  process.env.EXPO_PUBLIC_API_URL = 'http://localhost:5000';
  const users = [{ id: 2, first_name: 'Alex', last_name: null, major: null, grad_year: 2027, car_id: 1, match: 75 }];
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => Response.json(users));
  assert.deepEqual(await fetchBrowseUsers(defaults), users);
  fetchMock.mock.mockImplementation(async () => Response.json([]));
  assert.deepEqual(await fetchBrowseUsers(defaults), []);
  fetchMock.mock.mockImplementation(async () => new Response('', { status: 500 }));
  await assert.rejects(fetchBrowseUsers(defaults), /server error 500/);
  fetchMock.mock.mockImplementation(async () => Response.json({ users }));
  await assert.rejects(fetchBrowseUsers(defaults), /unexpected user list/);
  fetchMock.mock.mockImplementation(async () => { throw new TypeError('Network unavailable'); });
  // No answer at all gets a message the user can act on
  await assert.rejects(fetchBrowseUsers(defaults), { message: NETWORK_ERROR });
  await assert.rejects(fetchBrowseSelf(), { message: NETWORK_ERROR });
  const controller = new AbortController();
  controller.abort();
  fetchMock.mock.mockImplementation(async (_url, { signal }) => {
    assert.equal(signal, controller.signal);
    signal.throwIfAborted();
  });
  await assert.rejects(fetchBrowseUsers(defaults, controller.signal), { name: 'AbortError' });
  delete process.env.EXPO_PUBLIC_API_URL;
  await assert.rejects(fetchBrowseUsers(defaults), /not configured/);
});

test('distance ordering matches displayed miles, keeps missing last, and does not mutate results', () => {
  const users = [1, 2, 3, 4, 5].map(id => ({ id }));
  const miles = { 1: null, 2: 12, 3: 0, 4: 4, 5: NaN };
  assert.deepEqual(sortByMilesAway(users, miles, 'distance').map(u => u.id), [3, 4, 2, 1, 5]);
  assert.deepEqual(sortByMilesAway(users, miles, '-distance').map(u => u.id), [2, 4, 3, 1, 5]);
  assert.deepEqual(users.map(u => u.id), [1, 2, 3, 4, 5]);
  assert.equal(sortByMilesAway(users, miles, 'first_name'), users);
  assert.equal(new URL(buildBrowseUrl('http://localhost:5000', {...defaults, sort: 'distance'})).search, '');
});

test('only empty or four-digit years can be applied', () => {
  for (const year of ['', '2028']) assert.equal(validGraduationYear(year), true);
  for (const year of ['2', '202', '20288', 'abcd']) assert.equal(validGraduationYear(year), false);
});

test('loads the current profile and reports authentication failures', async t => {
  const previous = process.env.EXPO_PUBLIC_API_URL;
  process.env.EXPO_PUBLIC_API_URL = 'http://localhost:5000/';
  t.after(() => {
    if (previous === undefined) delete process.env.EXPO_PUBLIC_API_URL;
    else process.env.EXPO_PUBLIC_API_URL = previous;
  });
  const mock = t.mock.method(globalThis, 'fetch', async url => {
    assert.equal(url, 'http://localhost:5000/api/users/me');
    return Response.json({id: 1, latitude: 0, longitude: 0});
  });
  assert.equal((await fetchBrowseSelf()).latitude, 0);
  mock.mock.mockImplementation(async () => new Response('', {status: 401}));
  await assert.rejects(fetchBrowseSelf(), /401/);
  await assert.rejects(fetchBrowseUsers(defaults), /401/);
});

test('browse shows the same no-connection message as the other screens', () => {
  assert.equal(BROWSE_NETWORK_ERROR, NETWORK_ERROR);
});

test('readJson always gives failed requests an error message', async () => {
  // Normal answers pass through
  assert.deepEqual(await readJson(Response.json({ token: 't' })), { token: 't' });
  assert.deepEqual(await readJson(Response.json({ error: 'Invalid credentials' }, { status: 400 })),
    { error: 'Invalid credentials' });
  // The sign-in token checks answer {"msg"} with no "error"
  assert.deepEqual(await readJson(Response.json({ msg: 'Token has expired' }, { status: 401 })),
    { msg: 'Token has expired', error: SERVER_ERROR });
  // An HTML error page, an empty body, and JSON that isn't an object
  assert.deepEqual(await readJson(new Response('<html>502</html>', { status: 502 })), { error: SERVER_ERROR });
  assert.deepEqual(await readJson(new Response('', { status: 500 })), { error: SERVER_ERROR });
  assert.deepEqual(await readJson(new Response('<html>ok?</html>', { status: 200 })), { error: SERVER_ERROR });
  assert.deepEqual(await readJson(Response.json([1, 2])), { error: SERVER_ERROR });
  assert.deepEqual(await readJson(Response.json({ error: '' }, { status: 413 })), { error: SERVER_ERROR });
});
