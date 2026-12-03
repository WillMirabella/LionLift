const { test } = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const Module = require('node:module');
const babel = require('@babel/core');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');

// Replace native views/maps for this Node rendering test; keep UserCard's real JSX.
const originalLoad = Module._load;
let navigation;
Module._load = function (id, parent, ...rest) {
  if (id === 'react-native') return {
    View: 'div', Text: 'span',
    Pressable: ({ accessibilityRole, ...props }) => React.createElement('button', { ...props, role: accessibilityRole }),
    StyleSheet: { create: styles => styles },
  };
  if (id === 'expo-router') return { router: { push: value => { navigation = value; } } };
  if (parent?.filename.endsWith('user-card.tsx') &&
      (id === './schedule/day-schedule' || id === '../components/map')) return () => null;
  return originalLoad.call(this, id, parent, ...rest);
};
const previousTs = require.extensions['.ts'];
const previousTsx = require.extensions['.tsx'];
function compile(mod, filename) {
  mod._compile(babel.transformFileSync(filename, {
    babelrc: false, configFile: false,
    presets: [require.resolve('babel-preset-expo')],
    plugins: [require.resolve('@babel/plugin-transform-modules-commonjs')],
  }).code, filename);
}
require.extensions['.ts'] = compile;
require.extensions['.tsx'] = compile;
const UserCard = require(path.join(__dirname, '../components/user-card.tsx')).default;
Module._load = originalLoad;
if (previousTs) require.extensions['.ts'] = previousTs; else delete require.extensions['.ts'];
if (previousTsx) require.extensions['.tsx'] = previousTsx; else delete require.extensions['.tsx'];

const user = { id: 7, first_name: 'Taylor', last_name: 'Test', major: 'CS', grad_year: 2028, car_id: null };
function render(record, props = {}) {
  return renderToStaticMarkup(React.createElement(UserCard, { user: record, ...props }));
}

test('uses the API score in compact, expanded and Map cards, including zero', () => {
  for (const props of [{}, { expanded: true }, { mapMode: true }]) {
    for (const match of [0, 75, 100]) {
      assert.match(render({ ...user, match }, props), new RegExp(`>${match}% match<`));
    }
  }
});

test('missing and invalid scores show unavailable, including the viewer Map card', () => {
  for (const match of [undefined, null, NaN, Infinity, -1, 101, '75']) {
    assert.match(render({ ...user, match }), />Match unavailable</);
  }
  assert.match(render({ id: 1, firstName: 'Viewer', lastName: 'Test' }, { mapMode: true }), />Match unavailable</);
});

test('fresh API records update the score and card navigation preserves the original record', () => {
  assert.match(render({ ...user, match: 20 }), />20% match</);
  const updated = { ...user, match: 85 };
  assert.match(render(updated, { milesAway: 4 }), />85% match</);
  assert.match(render(updated, { milesAway: 4 }), />4 miles away</);
  UserCard({ user: updated }).props.onPress();
  assert.equal(navigation.pathname, '/(app)/browse/user-profile');
  assert.deepEqual(JSON.parse(navigation.params.user), updated);
});
