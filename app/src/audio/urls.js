// Addresses of the recordings in a production build, where every file gets a name with a hash. Not imported by the dev server: it would
// turn this into one request per file at the start of the page.
export const URLS = import.meta.glob('./samples/**/*.ogg', { query: '?url', import: 'default', eager: true });
