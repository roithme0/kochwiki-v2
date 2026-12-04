const integerFormatter = new Intl.NumberFormat('de-DE');

/** Formats a finite number scaled by a ratio of positive integers in German, rounded to tenths. Positive scaled values below 0.05 are shown as < 0,1. */
export function formatScaledNumber(
  value: number,
  multiplier: number,
  divisor: number,
): string {
  // Round the decimal as a rational number to avoid floating-point half-tie errors.
  const [coefficient, exponentText] = Math.abs(value).toString().split('e');
  const [whole, fraction = ''] = coefficient.split('.');
  const exponent = Number(exponentText ?? 0) - fraction.length;
  let numerator = BigInt(whole + fraction) * BigInt(multiplier) * 10n;
  let denominator = BigInt(divisor);
  if (exponent >= 0) {
    numerator *= 10n ** BigInt(exponent);
  } else {
    denominator *= 10n ** BigInt(-exponent);
  }
  const tenths = (numerator * 2n + denominator) / (denominator * 2n);
  if (value > 0 && tenths === 0n) return '< 0,1';
  const integer = integerFormatter.format(tenths / 10n);
  const decimal = tenths % 10n;
  return `${value < 0 && tenths !== 0n ? '-' : ''}${integer}${decimal ? `,${decimal}` : ''}`;
}
