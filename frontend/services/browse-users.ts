import type { BrowseOptions } from './browse-options';

// Only the public fields needed by Browse, not the full account model.
export type BrowseUser = {
  id: number;
  first_name: string | null;
  last_name: string | null;
  major: string | null;
  grad_year: number | null;
  car_id: number | null;
  match?: number | null;
  schedule_hours?: ([number, number] | null)[] | null;
  gender?: string | null;
  description?: string | null;
  preferred_payment?: string | null;
  latitude?: number | null;
  longitude?: number | null;
};

export function buildBrowseUrl(baseUrl: string, options: BrowseOptions) {
  const query = new URLSearchParams();
  // Distance is sorted using the same route-distance values displayed on cards.
  if (options.sort && !options.sort.includes('distance')) query.set('sort', options.sort);
  if (options.role) query.set('role', options.role);
  if (options.gender) query.set('gender', options.gender);
  if (options.graduationYear) query.set('grad_year', options.graduationYear);
  // The server ignores case and extra spaces; blank text searches nothing
  const name = options.name?.trim();
  if (name) query.set('name', name);
  return `${baseUrl.replace(/\/+$/, '')}/api/users/${query.size ? `?${query}` : ''}`;
}

export async function fetchBrowseUsers(options: BrowseOptions, signal?: AbortSignal): Promise<BrowseUser[]> {
  const baseUrl = process.env.EXPO_PUBLIC_API_URL;
  if (!baseUrl) throw new Error('The server address is not configured.');
  const response = await fetch(buildBrowseUrl(baseUrl, options), { signal });
  if (!response.ok) throw new Error(`Could not load users (server error ${response.status}).`);
  const users: unknown = await response.json();
  if (!Array.isArray(users) || !users.every(user =>
    user && typeof user.id === 'number' &&
    (user.first_name === null || typeof user.first_name === 'string') &&
    (user.last_name === null || typeof user.last_name === 'string') &&
    (user.major === null || typeof user.major === 'string') &&
    (user.grad_year === null || typeof user.grad_year === 'number') &&
    (user.car_id === null || typeof user.car_id === 'number')
  )) throw new Error('The server returned an unexpected user list.');
  return users;
}

export async function fetchBrowseSelf(signal?: AbortSignal): Promise<BrowseUser> {
  const baseUrl = process.env.EXPO_PUBLIC_API_URL;
  if (!baseUrl) throw new Error('The server address is not configured.');
  // The existing app-wide auth fetch wrapper supplies the current session token.
  const response = await fetch(`${baseUrl.replace(/\/+$/, '')}/api/users/me`, { signal });
  if (!response.ok) throw new Error(`Could not load your profile (server error ${response.status}).`);
  const user = await response.json();
  if (!user || typeof user.id !== 'number') throw new Error('The server returned an unexpected profile.');
  return user;
}

export function sortByMilesAway(users: BrowseUser[], miles: Record<number, number | null>, sort: BrowseOptions['sort']) {
  if (sort !== 'distance' && sort !== '-distance') return users;
  return [...users].sort((a, b) => {
    const left = miles[a.id];
    const right = miles[b.id];
    const leftMissing = left == null || !Number.isFinite(left);
    const rightMissing = right == null || !Number.isFinite(right);
    if (leftMissing && rightMissing) return 0;
    if (leftMissing) return 1;
    if (rightMissing) return -1;
    return sort === 'distance' ? left - right : right - left;
  });
}
