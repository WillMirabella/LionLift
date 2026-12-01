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

### User view selector (issue #24)

Find Drivers has one Display options icon on the right of its screen header.
It opens a menu with a View section containing Compact and Expanded choices.
The selected choice has a checkmark and light blue background. Selecting a view
closes the menu and updates every card together. The menu can also be dismissed
by tapping outside it or with Android Back / web Escape.
The same menu also contains the sorting and filtering controls described below.

Compact is selected initially. The screen holds one `expanded` state and passes
it to `components/user-view-selector.tsx` and every `UserCard`. The selector
handles its own menu visibility and reports selections through `onChange`.
Controls have accessibility labels and at least 44-pixel touch targets.

Compact shows the user's name and driver/rider status. Expanded also shows
major and graduation year. Both layouts use the same API user record.

To check this feature, open Browse with users available from the backend.
Select Expanded and confirm each card shows additional details, then select
Compact and confirm those details are hidden. Dismissing the menu without
selecting a view preserves the layout.

### Verify changes

- Install dependencies with `npm ci` (Node.js 22.13 or newer).
- Run `npm run lint` and `npm run typecheck`.
- Run `npx expo start`, then open the app in Expo Go.
- Confirm Find Drivers appears first. Tap Map, Profile, and Find Drivers and
  confirm the screen title and selected tab change together.
- Check that only three tabs appear, the header matches the selected screen, and
  the tab bar reaches the bottom safe area without an extra blank strip.
- Open `/`, `/sign-in`, `/find-drivers`, `/map`, and `/profile` in the browser to check routes.
- For browser preview, run `npm run web`.


### Filtering and sorting — issue #62

Browse requests `/api/users/` using `EXPO_PUBLIC_API_URL`, the same backend base
URL setting used by the authentication screens. The endpoint is provided by
Ian's PR #59, which is now merged into main. Set the URL in your local Expo
`.env` file and restart Expo. On a physical phone, use a server address reachable
from the phone, not localhost. Browser testing also needs backend CORS support.

Sort choices are default order, first name (A–Z or Z–A), and graduation year
(earliest or latest first). Filters include everyone/drivers/riders and an
optional four-digit graduation year. Apply saves selections and requests users;
Reset clears sorting and filtering and requests the default list. Dismissing
without Apply discards edits when reopened. Older requests are cancelled when
new options are applied or Browse unmounts.

Browse shows loading, error/retry, and empty-result states. Successful responses
render through `UserCard`, keyed by the API's `id`. The card uses `first_name`,
`last_name`, `major`, `grad_year`, and `car_id` directly, retaining the backend's
field names. A non-null `car_id` identifies a driver, matching the backend filter.
Missing names, majors, and graduation years have text fallbacks. Cards do not
show sample distances, match percentages, or schedules. The private account
model is not used for the public browse response.

Request tests (Node 22.6+):

```bash
node --experimental-strip-types --test tests/browse-users.test.mjs
```

Manual checks: Apply combined filters, reopen to confirm selections, dismiss
unsaved edits, Reset, reject an incomplete year, switch views, retry a failed
request, and verify no matching users. Change filters quickly to check that an
older response does not overwrite the newer results. Verify scrolling and menu
controls on a small screen.

The frontend request client was checked against the merged browse route over
HTTP with a separate PostgreSQL test database: combined role/year filters,
name sorting, riders, no matches, Reset, and exclusion of private fields passed.
The temporary test database was removed; no sample users were added to the app.
Full device verification remains pending. Authentication changes in the team's
unmerged work will need to be integrated once available on main.
