// Long work in small pieces: a function that takes long is written as a generator (name...Steps) that yields between its pieces. Whoever has
// time to spare calls next() until it is done, whoever needs the result at once takes it with drain().
/** Runs a generator to its end and returns its result. */
export function drain(gen) { for (;;) { const r = gen.next(); if (r.done) return r.value; } }
