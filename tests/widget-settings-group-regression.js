const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const config = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname, '../shinigami.state/ShinigamiConfig.js'), 'utf8').replace(/^\.pragma library\s*/, ''), config);
const json = value => JSON.parse(JSON.stringify(value));
const mappings = {
  'shinigami.update-center': 'G19',
  'shinigami.onedrive': 'G20',
  'shinigami.wallpaper-manager': 'G21',
  'shinigami.indicators': 'G22'
};
for (const [id, group] of Object.entries(mappings)) {
  assert.equal(config.isGroupId(group), true, `${group} must accept widget settings`);
  assert.equal(config.widgetSettingsGroupId(`G:${id}`), group);
}
const legacy = json(config.defaultConfig());
legacy.widgets.G3 = { 'shinigami.status': { enabled: true }, 'shinigami.update-center': { packageBadge: false } };
legacy.widgets['G:shinigami.wallpaper-manager'] = { color: 'color02' };
legacy.widgets['G:shinigami.onedrive'] = { enabledV2: false };
legacy.widgets['G:shinigami.indicators'] = { color: 'color04' };
legacy.widgets['G:other.plugin'] = { enabled: false };
legacy.widgets.G21 = { color: 'color05' };
const oldLayout = [legacy.order, legacy.splits, legacy.v2Layout];
const next = json(config.normalize(legacy));
assert.deepEqual(next.widgets.G19['shinigami.update-center'], { packageBadge: false });
assert.deepEqual(next.widgets.G3, { 'shinigami.status': { enabled: true } });
assert.deepEqual(next.widgets.G20, { enabledV2: false });
assert.deepEqual(next.widgets.G21, { color: 'color05' });
assert.deepEqual(next.widgets.G22, { color: 'color04' });
assert.deepEqual(next.widgets['G:other.plugin'], { enabled: false });
for (const id of Object.keys(mappings)) assert.equal(next.widgets[`G:${id}`], undefined);
assert.deepEqual([next.order, next.splits, next.v2Layout], oldLayout);
assert.deepEqual(json(config.normalize(next)), next);
console.log('Numbered widget settings and legacy compatibility passed');
