import { HttpError } from '../errors.js';

const FREE_FROM = 5000;
const OPTIONS = [
  { code: 'standard', name: 'Standard', price: 495 },
  { code: 'express', name: 'Express', price: 1295 },
  { code: 'pickup', name: 'Pick up in the shop', price: 0 },
];

/** The options for a basket of `total` cents. Standard is free from 50 euros. */
export function optionsFor(total) {
  return OPTIONS.map((option) => {
    if (option.code === 'standard' && total >= FREE_FROM) option.price = 0;
    return option;
  });
}

/** One option at its normal price. */
export function getOption(code) {
  const option = OPTIONS.find((o) => o.code === code);
  if (!option) throw new HttpError(404, 'No such shipping option');
  return option;
}
