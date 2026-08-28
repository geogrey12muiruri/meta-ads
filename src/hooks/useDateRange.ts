"use client";

import { useState } from "react";

export function useDateRange(initial: 7 | 14 | 30 = 7) {
  const [range, setRange] = useState<7 | 14 | 30>(initial);
  return { range, setRange };
}
