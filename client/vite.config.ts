import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { codecovVitePlugin } from "@codecov/vite-plugin";
import { execSync } from "child_process";
import { readFileSync } from "fs";
import { fileURLToPath } from "url";
import { dirname, resolve } from "path";

// Get the directory name of the current module
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Read version from package.json using absolute path
const packageJson = JSON.parse(
  readFileSync(resolve(__dirname, "package.json"), "utf-8")
);

// Get git version for dev builds
const getVersion = (mode: string): string => {
  // Check if git version was provided via build arg (for Docker dev builds)
  if (process.env.VITE_GIT_VERSION) {
    return process.env.VITE_GIT_VERSION;
  }

  // For local development mode, use git describe
  if (mode === "development") {
    try {
      return execSync("git describe --tags", { encoding: "utf-8" }).trim();
    } catch {
      // Fallback to package.json version if git command fails
      return packageJson.version;
    }
  }

  // Production builds use package.json version
  return packageJson.version;
};

export default defineConfig(({ mode } = { mode: "development", command: "serve" }) => {
  return {
    define: {
      __APP_VERSION__: JSON.stringify(getVersion(mode)),
    },
    plugins: [
      react(),
      // Put the Codecov vite plugin after all other plugins
      codecovVitePlugin({
        // Allow running locally without upload error
        enableBundleAnalysis: process.env.CI !== undefined,
        bundleName: "template",
        oidc: {
          useGitHubOIDC: true,
        },
      }),
    ],
    resolve: {
      alias: {
        "@": resolve(__dirname, "./src"),
      },
    },
    server: {
      port: parseInt(process.env.VITE_PORT || "5173", 10),
      proxy: {
        "/api": {
          target: process.env.VITE_API_URL || "http://localhost:5000",
          changeOrigin: true,
        },
      },
    },
    test: {
      globals: true,
      environment: "jsdom",
      setupFiles: ["./src/test/setup.ts"],
      coverage: {
        provider: "v8",
        reporter: ["text", "lcov"],
      },
    },
    build: {
      modulePreload: {
        polyfill: false,
      },
      rollupOptions: {
        output: {
          manualChunks(id) {
            // HeroUI core UI library and icon renderer
            if (id.includes("node_modules/@heroui/") || id.includes("node_modules/@iconify/")) {
              return "hero";
            }
            // React Aria / React Stately — accessibility primitives used by HeroUI
            if (
              id.includes("node_modules/react-aria-components") ||
              id.includes("node_modules/@react-aria/") ||
              id.includes("node_modules/@react-stately/") ||
              id.includes("node_modules/@react-types/")
            ) {
              return "react-aria";
            }
            // React and related core libraries
            if (
              id.includes("node_modules/react/") ||
              id.includes("node_modules/react-dom/") ||
              id.includes("node_modules/react-router/")
            ) {
              return "react-vendor";
            }
            // Generic OIDC authentication library
            if (
              id.includes("node_modules/oidc-client-ts") ||
              id.includes("node_modules/react-oidc-context") ||
              id.includes("node_modules/jose")
            ) {
              return "auth";
            }
          },
        },
      },
      chunkSizeWarningLimit: 600,
      sourcemap: mode === "development" ? true : "hidden",
    },
  };
});
