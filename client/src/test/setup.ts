import "@testing-library/jest-dom/vitest";
import { vi } from "vitest";
import React from "react";

// Mock @iconify/react globally to prevent its internal timer from firing
// after jsdom teardown and throwing "window is not defined".
vi.mock("@iconify/react", () => ({
  Icon: (props: { [key: string]: unknown }) => {
    return React.createElement("span", props);
  },
}));

// Polyfill Web Animations API not available in jsdom
if (!HTMLElement.prototype.getAnimations) {
  HTMLElement.prototype.getAnimations = () => [];
}

// HeroUI observes tab-list dimensions; jsdom does not implement ResizeObserver.
if (!globalThis.ResizeObserver) {
  globalThis.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
}

// Polyfill localStorage for jsdom environments that lack a full Storage implementation
const localStorageStore: Record<string, string> = {};
const localStorageMock: Storage = {
  getItem: (key: string) => localStorageStore[key] ?? null,
  setItem: (key: string, value: string) => {
    localStorageStore[key] = value;
  },
  removeItem: (key: string) => {
    delete localStorageStore[key];
  },
  clear: () => {
    Object.keys(localStorageStore).forEach((k) => {
      delete localStorageStore[k];
    });
  },
  get length() {
    return Object.keys(localStorageStore).length;
  },
  key: (index: number) => Object.keys(localStorageStore)[index] ?? null,
};
Object.defineProperty(window, "localStorage", { value: localStorageMock, writable: true });

Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: (query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false,
  }),
});
