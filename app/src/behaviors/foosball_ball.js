// The ball of the table football. {"behavior": "foosball_ball"}. It only tells foosball.js where it is.
export const foosBalls = new Set();
export default { name: 'foosball_ball', setup(node, hs, sys) { this.sys = sys; foosBalls.add(this); }, dispose() { foosBalls.delete(this); } };
