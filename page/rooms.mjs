// The rooms in the order they come, their names, and where one stands when one jumps there: x, z, looking at x, z, height of the floor, head up or down. Three axes, metres.
export const ROOMS = [
  { id: 'f1_foyer', name: 'Foyer', at: [5.75, -1.1, 6.3, -7, 0, -0.05] },
  { id: 'f1_dining', name: 'Dining room', at: [6.1, -5.5, 8.4, -10.6, 0, -0.16] },
  { id: 'f1_living', name: 'Living room', at: [9.75, -5.8, 14.7, -10, 0, -0.1] },
  { id: 'f1_kitchen', name: 'Kitchen', at: [5.6, -5.7, 1.2, -9.7, 0, -0.12] },
  { id: 'f1_study', name: 'Study', at: [3.55, -3.15, 0.69, -1.78, 0, -0.16] },
  { id: 'f1_mudhall', name: 'Back hall', at: [10.35, -3.5, 15.4, -3.75, 0, -0.1] },
  { id: 'f2_hall', name: 'Upstairs hall', at: [7.3, -5.6, 5, -3, 3.4, -0.2] },
  { id: 'f2_primary', name: 'Main bedroom', at: [1, -7.6, 4.3, -10.4, 3.4, -0.16] },
  { id: 'f2_primary_bath', name: 'Main bath', at: [3.4, -5.4, 0.6, -4.3, 3.4, -0.2] },
  { id: 'f2_closet', name: 'Dressing room', at: [4, -2.4, 0.6, -1.2, 3.4, -0.1] },
  { id: 'f2_kid', name: "Child's room", at: [9.5, -7.1, 11, -11, 3.4, -0.16] },
  { id: 'f2_guest', name: 'Guest room', at: [13.3, -7.2, 14.9, -10.8, 3.4, -0.16] },
  { id: 'f2_hallbath', name: 'Bathroom', at: [7.4, -7.3, 6.8, -11, 3.4, -0.14] },
  { id: 'f2_office', name: 'Office', at: [10.8, -3.6, 14, -0.7, 3.4, -0.16] },
  { id: 'f3_loft', name: 'Loft', at: [11.9, -7.2, 3, -5.5, 6.49, -0.1] },
  { id: 'f1_laundry', name: 'Laundry', at: [15.2, -1.7, 12.4, -0.6, 0, -0.16] },
  { id: 'f1_powder', name: 'Powder room', at: [10.9, -2.2, 10.1, -0.3, 0, -0.3] },
  { id: 'garage', name: 'Garage', at: [22.2, -7.4, 17.6, -2.6, -0.4, -0.16] },
  { id: 'ext_yard', name: 'Garden', at: [7.6, -21.6, 9.3, -12, -0.3, 0.05] },
  { id: 'ext_street', name: 'Street', at: [5, 17, 10.4, 0, -0.3, 0.06] },
];
const EXT = ['ext_yard', 'ext_house', 'ext_street'], LOW = ['f1_foyer', 'f1_dining', 'f1_living', 'f1_kitchen', 'f1_study', 'f1_mudhall', 'f1_laundry', 'f1_powder'], UP = ['f2_hall', 'f2_primary', 'f2_primary_bath', 'f2_kid', 'f2_guest', 'f2_hallbath', 'f2_office'];
/** What one can see from a room; most doors stand open. A room that is not here sees everything. */
export const SEE = { ...Object.fromEntries(LOW.map((id) => [id, [...LOW, ...UP, ...EXT]])), ...Object.fromEntries(UP.map((id) => [id, [...UP, 'f1_foyer', 'f1_dining', 'f2_closet', 'f3_loft', ...EXT]])), f2_closet: ['f2_closet', ...UP, ...EXT], f3_loft: ['f3_loft', 'f1_foyer', ...UP, ...EXT], garage: ['garage', 'f1_mudhall', ...EXT] };
/** The blocks in their order; the first ones have to be there before anything is shown. */
export const ORDER = ['air', 'f1_foyer', 'sun', 'f1_dining', 'f2_hall', 'f1_living', 'f1_kitchen', 'ext_yard', 'f1_study', 'ext_house', 'ext_street', 'f1_mudhall', 'f2_primary', 'f2_primary_bath', 'f3_loft', 'f2_kid', 'f2_guest', 'f2_office', 'f2_closet', 'f2_hallbath', 'f1_laundry', 'garage', 'f1_powder'];
export const FIRST = ['air', 'sun', 'f1_foyer', 'f1_dining'];
