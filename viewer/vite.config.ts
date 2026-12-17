import { execSync } from "node:child_process";
import { defineConfig } from "vite";

// the branch the encyclopedia's Edit buttons open on GitHub
function branch(): string {
  if (process.env.VITE_BRANCH) return process.env.VITE_BRANCH;
  if (process.env.GITHUB_REF_NAME) return process.env.GITHUB_REF_NAME;
  try { return execSync("git rev-parse --abbrev-ref HEAD", { encoding: "utf8" }).trim(); } catch { return "main"; }
}

export default defineConfig({
  base: "./",
  build: { chunkSizeWarningLimit: 6000, target: "es2022" },
  define: { "import.meta.env.VITE_BRANCH": JSON.stringify(branch()) },
  server: { fs: { allow: [".."] } },
});
