import { build } from "esbuild";
import { copyFile, mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const output = path.join(root, "src", "FbcHackApp.Web", "wwwroot", "lib", "fluentui");
await mkdir(path.join(output, "icons"), { recursive: true });
await mkdir(path.join(output, "licenses"), { recursive: true });
await build({
  absWorkingDir: root,
  entryPoints: ["client/fluent.js"],
  outfile: path.join(output, "fluent.js"),
  bundle: true,
  minify: true,
  format: "esm",
  target: "es2022",
  legalComments: "linked",
});
for (const name of ["home", "table", "chat", "shield", "sign_out", "info", "search", "document", "checkmark_circle"]) {
  const file = `${name}_24_regular.svg`;
  await copyFile(
    path.join(root, "node_modules", "@fluentui", "svg-icons", "icons", file),
    path.join(output, "icons", file),
  );
}
await copyFile(path.join(root, "client", "THIRD-PARTY-NOTICES.txt"),
  path.join(output, "licenses", "fluentui.txt"));
await copyFile(path.join(root, "node_modules", "@fluentui", "tokens", "LICENSE"),
  path.join(output, "licenses", "tokens.txt"));
await copyFile(
  path.join(root, "node_modules", "tslib", "LICENSE.txt"),
  path.join(output, "licenses", "tslib.txt"),
);
console.log("Built local Fluent UI components, selected official icons and license notices.");
