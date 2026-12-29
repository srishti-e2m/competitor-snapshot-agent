const fs = require('node:fs');
const path = require('node:path');
const api = (process.env.API_URL || '').replace(/\/+$/, '');
if (!/^https:\/\/[^/]+/.test(api)) {
  throw new Error('Set API_URL to the HTTPS Railway backend URL before building.');
}
const out = path.join(__dirname, 'public');
fs.mkdirSync(out, { recursive: true });
for (const file of ['index.html', 'styles.css', 'app.js', 'presentation.html', 'presentation.css', 'presentation.js', 'signal-brief-presentation.pdf']) {
  fs.copyFileSync(path.join(__dirname, file), path.join(out, file));
}
fs.writeFileSync(path.join(out, 'config.js'), 'const API_URL = ' + JSON.stringify(api) + ';\n');
