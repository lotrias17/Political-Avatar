// Pole colours per broad axis, in the style of 8values: [negative pole, positive pole].
// Negative = Equality, Liberty, Progress, Globe, Sustainability; positive = the opposite.
export const AXIS_COLORS: Record<string, [string, string]> = {
  economic: ["#f44336", "#00897b"],   // Equality red · Markets teal
  civil: ["#f9c623", "#3f51b5"],      // Liberty yellow · Authority indigo
  societal: ["#9c27b0", "#8bc34a"],   // Progress purple · Tradition green
  diplomatic: ["#03a9f4", "#ff9800"], // Globe blue · Nation orange
  development: ["#2e7d32", "#8d6e63"], // Sustainability green · Growth brown
};

// Quadrant colours of the classic Political Compass (politicalcompass.org).
export const QUADRANT_COLORS = {
  authLeft: "#ff7575",
  authRight: "#42aaff",
  libLeft: "#9aed97",
  libRight: "#c09aec",
};
