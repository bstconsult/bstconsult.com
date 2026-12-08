// Runs the boot script of a built page against stand-ins for the browser
// objects it touches, and reports where it would send the visitor.
//
// stdin:  {"script": "<the script>", "cases": [{...}, ...]}
// stdout: a JSON list with, for each case, the URL given to
//         location.replace, or null when the page stays where it is.
//
// A case may set: lang (of the page), languages (navigator.languages),
// storage (an object, or "blocked" to make every read throw), referrer,
// protocol, search, hash. Used by tests/test_site.py.
'use strict';

const vm = require('node:vm');

function run(script, c) {
  let target = null;
  const root = {
    lang: c.lang,
    setAttribute() {},
    classList: { add() {} },
  };
  const sandbox = {
    document: { documentElement: root, referrer: c.referrer || '' },
    navigator: { languages: c.languages, language: (c.languages || [])[0] },
    location: {
      protocol: c.protocol || 'https:',
      origin: 'https://bstconsult.com',
      search: c.search || '',
      hash: c.hash || '',
      replace(url) { target = url; },
    },
    localStorage: {
      getItem(key) {
        if (c.storage === 'blocked') throw new Error('storage is blocked');
        const data = c.storage || {};
        return Object.prototype.hasOwnProperty.call(data, key) ? data[key] : null;
      },
    },
    window: { matchMedia() { return { matches: false }; } },
  };
  vm.runInNewContext(script, sandbox);
  return target;
}

let input = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', (chunk) => { input += chunk; });
process.stdin.on('end', () => {
  const { script, cases } = JSON.parse(input);
  process.stdout.write(JSON.stringify(cases.map((c) => run(script, c))));
});
