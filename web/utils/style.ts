import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * Tailwind 클래스를 합칩니다(조건부 클래스 + 충돌 해결). shadcn `cn` 별칭입니다.
 * @param {ClassValue[]} inputs - 합칠 클래스
 * @returns {string} 합친 클래스
 * @example
 * cn("p-2", false && "hidden", "p-4"); // "p-4"
 */
export const cn = (...inputs: ClassValue[]) => twMerge(clsx(inputs));
