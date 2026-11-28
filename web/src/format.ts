// A match score in [-1, 1], signed with two decimals ("+0.88", "−0.12").
export const score = (x: number) => `${x > 0.005 ? "+" : x < -0.005 ? "−" : ""}${Math.abs(x).toFixed(2)}`;
