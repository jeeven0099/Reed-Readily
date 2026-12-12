// Things the browser page shares between its two scripts.
// reed.js (a module) draws Reed and puts these two controls on window;
// app.js (a plain script) calls them.
interface ReedFigureApi {
  mood(name?: "idle" | "thinking" | "happy" | "concern" | string): void;
  wave(): void;
}

interface Window {
  ReedFigure?: ReedFigureApi;
}
