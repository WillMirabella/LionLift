This directory will contain our frontend mobile application.
We will be using Expo for development of React Native.

### Setup on your machine

- Move into the frontend directory
  - cd frontend
- Install dependencies
  - npm ci

### Running the app

- Start the server (from the frontend directory)
  - npx expo start
- Scan the QR code with your phone or choose an option on your computer

### Navigation

`frontend/index.ts` starts Expo Router; it is the entry point configured in
`package.json`. `app/index.tsx` is a different file: it redirects the root
route `/` to `/sign-in` and is hidden from the tab bar.

`app/(app)/_layout.tsx` defines `NavBar`, with **Find Drivers**, **Map**, and
**Profile** tabs. Each tab's title is also its screen header. Each route file
contains its screen component directly:

- `app/(app)/find-drivers.tsx` defines `FindDriversScreen`.
- `app/(app)/map.tsx` defines `MapScreen`.
- `app/(app)/profile.tsx` defines `ProfileScreen`.

The screens share `components/placeholder-screen.tsx` and
`constants/screen-styles.ts`. Update those files to change all placeholder cards.
Build each feature in its route file and keep reusable components in
`components/`, which also contains `user-card.tsx`. Driver search, the interactive
map, and profile editing are future work.

The tab bar's height includes the device's bottom safe area so controls stay
above the home indicator. It does not add a separate minimum-height gap.
The unused `App.tsx` starter has been removed.

Keep `package-lock.json` committed alongside dependency changes. It records exact
versions for consistent installs across teammates and supports `npm ci`.

### Browse filtering and sorting — issue #62

The Browse screen lives in `app/(app)/browse/browse.tsx`. Its options menu contains
Compact/Expanded, sorting, and filters. Selections update immediately; there is
no Apply button. Reset clears filters and sorting without changing the card view.
A graduation year applies when all four digits are entered, or when cleared.
An incomplete year keeps the last valid year applied. Gender is a text field to
match the free-text gender used by Profile; leave it blank for any gender.

Sort by first name, graduation year, or distance in either direction. Filter by
role (driver/rider), gender, and graduation year together. Name/year sorting and
filters use `/api/users/` with the backend names `sort`, `role`, `gender`, and
`grad_year`. Distance sorting uses the existing `/api/users/miles-away` route,
so ordering matches the route-distance values displayed on the cards. Missing
distances appear last in both directions. A notice explains unavailable locations.

Set `EXPO_PUBLIC_API_URL` in a local Expo `.env` and restart Expo. A physical phone
needs a reachable server address. Requests use main's app-wide authentication
wrapper and `/api/users/me` for the signed-in viewer. Results retain snake_case
API names and use `id` as the list key. Card navigation passes the original record
to main's current Profile screen. Refresh-on-focus, mini maps, and card layouts
are preserved. Missing distance is shown as unavailable, never an invented zero.

Loading, error/retry, and no-results states are included. Requests are cancelled
when options change or Browse loses focus; obsolete responses cannot overwrite
new results. No sample users or database seeds are included in the app.

### Verification and remaining work

```bash
npm run lint
npm run typecheck
node --experimental-strip-types --test tests/browse-users.test.mjs
npx expo export --platform ios --output-dir /tmp/lionlift-ios-check
```

The five frontend service tests, lint, and iOS export pass. An isolated HTTP and
PostgreSQL check also passed using the actual frontend services and authentication
wrapper: combined filters, default/reset results, name/distance ordering, missing
locations, empty results, and 401 sign-out. The selected backend route/profile/location
and system suite has 82 passing tests and 10 failures after PR #126 merged: the
removed `/api/users/all-locations` endpoint returns 404. The same failure was
reproduced on main. This PR does not change backend files. Test fixtures were
confined to test databases.

Project-wide typechecking still fails on existing main errors: the same dependency
installation reports 22 errors on main and 13 on this branch. No errors remain in
the new Browse screen, menu, browse services, or UserCard. These counts describe
main commit `8cd9705` and may change as teammates update shared files.

Before marking the PR ready, check the complete screen on a device: open/close the
menu, combine filters, enter/clear a year and gender, Reset, change sorting, switch
Compact/Expanded, navigate to a profile, and return to Browse. Native map rendering
and touch/keyboard behavior need this check; bundle export is not a device test.
Main's remaining match/schedule placeholders and broader Map integration belong
to issue #102.
