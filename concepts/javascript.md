# javascript

JavaScript (JS) is a dynamic, weakly typed, prototype-based programming language created by Brendan Eich at Netscape in ten days in 1995. It was standardized as ECMAScript (ECMA-262) in 1997 and has since become the only language that runs natively in web browsers, making it effectively the universal language of the client-side web.

With the arrival of Node.js in 2009 and the V8 engine's JIT compilation, JavaScript expanded to the server side. Today it runs in browsers, servers, edge workers, mobile apps (React Native), desktop apps (Electron), and embedded environments.

---

## The event loop and concurrency model

JavaScript is single-threaded: only one piece of code executes at a time on the main thread. Concurrency is achieved through an **event loop** rather than OS threads.

The runtime maintains several queues:

- **Call stack** — synchronous function frames; code executes here.
- **Macrotask queue** (task queue) — entries from `setTimeout`, `setInterval`, I/O callbacks, and UI events. The event loop picks one macrotask per iteration.
- **Microtask queue** — entries from resolved Promises and `queueMicrotask()`. The entire microtask queue is drained *before* the next macrotask begins.
- **Render steps** — in browsers, layout and paint happen between macrotask iterations.

```
┌─────────────────────────┐
│        Call Stack        │
└────────────┬────────────┘
             │ empty?
             ▼
┌─────────────────────────┐
│   Drain microtask queue  │  ← Promise .then / .catch / .finally
└────────────┬────────────┘
             │ empty?
             ▼
┌─────────────────────────┐
│  Next macrotask (if any) │  ← setTimeout, I/O, events
└─────────────────────────┘
```

Understanding this ordering is critical for predicting execution order in async code. A Promise chain resolves before any pending `setTimeout(fn, 0)` callback runs.

---

## Asynchronous programming — three generations

### 1. Callbacks (ES1–ES5)

The original async pattern: pass a function to be called when an operation completes.

```js
fs.readFile('data.json', 'utf8', function (err, data) {
  if (err) throw err;
  JSON.parse(data);
});
```

**Callback hell** arises when operations depend on each other, producing deeply nested, hard-to-follow pyramids of doom. Error handling must be repeated at every level.

### 2. Promises (ES6 / ES2015)

A `Promise` represents a value that may be available now, later, or never. It is in one of three states: *pending*, *fulfilled*, or *rejected*.

```js
fetch('/api/data')
  .then(res  => res.json())
  .then(data => process(data))
  .catch(err => console.error(err))
  .finally(() => hideSpinner());
```

Key properties:
- Chains are flat, not nested.
- A `.catch()` anywhere in the chain handles rejections from all preceding steps.
- `Promise.all([p1, p2, p3])` — resolves when all resolve; rejects on first rejection.
- `Promise.allSettled([...])` — waits for all, gives each outcome.
- `Promise.race([...])` — resolves/rejects with the first settled promise.
- `Promise.any([...])` — resolves with the first fulfilled value; rejects only if all reject.

### 3. async / await (ES2017)

Syntactic sugar over Promises that lets you write asynchronous code in a synchronous style.

```js
async function loadUser(id) {
  try {
    const res  = await fetch(`/users/${id}`);
    if (!res.ok) throw new Error(res.statusText);
    const user = await res.json();
    return user;
  } catch (err) {
    console.error('Failed to load user:', err);
    throw err;
  }
}
```

`await` suspends the *current async function* (not the whole thread) until the awaited Promise settles. The function is resumed as a microtask when the promise resolves. An `async` function always returns a Promise.

**Common pitfalls:**
- Forgetting `await` silently returns a pending Promise instead of the value.
- Using `await` inside `Array.forEach` does not pause the outer loop — use `for...of` or `Promise.all` instead.
- Top-level `await` is supported in ES modules but not in CommonJS.

---

## Generators and iterators

Generators (`function*`) are functions that can pause mid-execution and resume, yielding values lazily. They underpin many async libraries and the `for...of` protocol.

```js
function* range(start, end) {
  for (let i = start; i < end; i++) yield i;
}
for (const n of range(0, 5)) console.log(n); // 0 1 2 3 4
```

Async generators (`async function*`) combine both, yielding Promises — useful for streaming data sources consumed with `for await...of`.

---

## The type system

JavaScript is dynamically and weakly typed. Type coercion is implicit and frequently surprising:

```js
[] + []   // ""
[] + {}   // "[object Object]"
{} + []   // 0  (parsed as empty block + unary +)
```

**TypeScript** — a Microsoft-maintained superset of JavaScript — adds optional static types, interfaces, generics, and enums. It compiles to plain JS and has become the de facto standard for large codebases.

---

## Module systems

| System | Syntax | Scope |
|---|---|---|
| CommonJS (CJS) | `require()` / `module.exports` | Node.js legacy; synchronous |
| ES Modules (ESM) | `import` / `export` | Browsers + modern Node; static, async |
| AMD | `define()` | Browser-only legacy (RequireJS) |

ESM is now the standard. `import` declarations are hoisted and resolved statically, enabling tree-shaking by bundlers.

---

## Ecosystem

- **Runtimes**: V8 (Chrome/Node), SpiderMonkey (Firefox), JavaScriptCore (Safari/Bun)
- **Server**: Node.js, Deno, Bun
- **Bundlers**: Vite, esbuild, Rollup, webpack
- **UI frameworks**: React, Vue, Svelte, Solid
- **Testing**: Vitest, Jest, Playwright (E2E)
- **Package managers**: npm, pnpm, yarn

---

## Relation to Java

Despite the name, JavaScript has no technical relationship to Java. The name was a marketing decision by Netscape to capitalize on Java's 1995 popularity. JavaScript's syntax borrows from C/Java, but its object model (prototypal inheritance) and dynamic nature are closer to Lisp or Self.
