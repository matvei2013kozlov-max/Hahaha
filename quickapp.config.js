const fs = require('fs');
const path = require('path');

// Keep pre-optimized PNG sprites untouched during emit so aiot-toolkit
// does not bloat palette-indexed assets.
class PreserveWatchImages {
  apply(compiler) {
    compiler.hooks.emit.tap({ name: 'PreserveWatchImages', stage: 1000 }, () => {
      const source = path.join(__dirname, 'src', 'common');
      const dest = path.join(__dirname, 'build', 'common');
      function copyDir(dir) {
        for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
          const full = path.join(dir, entry.name);
          if (entry.isDirectory()) {
            copyDir(full);
          } else if (/\.(png|jpe?g)$/i.test(entry.name)) {
            const target = path.join(dest, path.relative(source, full));
            fs.mkdirSync(path.dirname(target), { recursive: true });
            fs.copyFileSync(full, target);
          }
        }
      }
      if (fs.existsSync(source)) copyDir(source);
    });
  }
}

module.exports = {
  postHook(config) {
    config.plugins.push(new PreserveWatchImages());
  },
};
