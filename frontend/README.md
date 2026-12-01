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

Browse keeps main's heading, FlatList, and expand/contract icon. The adjacent
options icon opens the filtering/sorting menu. The menu is in the visible page
heading because the navigation header is hidden on main.

Sort by first name (A–Z/Z–A) or graduation year (earliest/latest), or use default
order. Filter by driver/rider and an optional four-digit graduation year.
Apply saves the options and requests results; Reset clears them and requests
the default list. Dismissing the menu discards unsaved changes on reopening.
The expand/contract icon controls every card independently of the filters.

Requests use `/api/users/` and `EXPO_PUBLIC_API_URL`, with the backend query
names `sort`, `role`, and `grad_year`. Set the server URL in a local Expo `.env`
file and restart Expo. A physical phone needs a reachable server address rather
than localhost. Browser requests also need backend CORS support.

Results keep the API's snake_case fields and use `id` as the list key, since
public results do not contain email. UserCard accepts these records alongside
the existing User model. It keeps main's styling, expanded layout, and tap-to-
Profile navigation. Only when opening Profile, `toProfileUser` supplies the
camelCase parameter names that the current Profile screen expects. It does
not invent private contact information or change the shared User model.

Loading, error/retry, and no-results states are included. A request is cancelled
when new options are applied or Browse unmounts, and aborted responses cannot
overwrite newer results. A failed request never falls back to sample users.

### Verification and remaining work

```bash
npm run lint
npm run typecheck
node --experimental-strip-types --test tests/browse-users.test.mjs
```

Check Apply with combined filters, sorting in both directions, Reset, an invalid
year, dismissing unsaved edits, empty results, retry, and quickly changing filters.
Verify that expand/contract still works and a card opens the selected profile.

This PR preserves main's existing placeholder card details and Map behavior.
Replacing sample distances, match percentages, and schedules and synchronizing
Map/Profile data belongs to #102. Gender filtering and distance sorting are
not implemented by this iteration. Distance sorting needs a valid viewer
location and should be checked with the team's authentication integration
(#117, not yet merged when this branch was updated).

Full-device verification is still pending. Project-wide typechecking reports
existing errors in StatusBar props and CustomTextInput. Browser startup also
has an existing react-native-maps compatibility error. These unrelated fixes
are not included in the filtering changes.
