import {copyFileSync, mkdirSync, existsSync} from "node:fs";

export function prepare(publicDir = "public") {
  mkdirSync(`${publicDir}/frames`, {recursive: true});
  copyFileSync(
    "node_modules/@fontsource-variable/cormorant-garamond/files/cormorant-garamond-latin-wght-normal.woff2",
    `${publicDir}/cormorant.woff2`,
  );
  if (publicDir === "public" && existsSync("../audio/tempo.wav")) {
    copyFileSync("../audio/tempo.wav", "public/tempo.wav");
  }
}

if (import.meta.main) prepare();
