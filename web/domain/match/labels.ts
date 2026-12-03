import type { Check } from "@/lib/api-types/schemas";

export const VERDICT: Record<Check["verdict"], string> = {
  met: "충족",
  partial: "부분 충족",
  unmet: "미충족",
  unknown: "확인 불가",
};

// 화면에 보이는 순서도 이 순서
export const KIND: Record<Check["kind"], string> = {
  requirement: "필수 요건",
  nice_to_have: "우대 사항",
  responsibility: "담당 업무",
  skill: "기술",
  qualification: "자격",
  condition: "근무 조건",
};

/**
 * 0~1 점수를 퍼센트 글자로 바꿉니다.
 * @param {number} score - 0~1 점수
 * @returns {string} 퍼센트 글자
 * @example
 * formatScore(0.82); // "82%"
 */
export const formatScore = (score: number) => `${Math.round(score * 100)}%`;

/**
 * 요건 판정을 KIND 순서대로 묶습니다. 빈 묶음은 뺍니다.
 * @param {Check[]} checks - 요건 판정 목록
 * @returns {{ kind: Check["kind"]; checks: Check[] }[]} 종류별 묶음
 */
export const groupByKind = (checks: Check[]) =>
  (Object.keys(KIND) as Check["kind"][])
    .map((kind) => ({ kind, checks: checks.filter((c) => c.kind === kind) }))
    .filter((g) => g.checks.length > 0);

/**
 * 충족한 요건 수를 셉니다.
 * @param {Check[]} checks - 요건 판정 목록
 * @returns {number} 충족 수
 */
export const countMet = (checks: Check[]) =>
  checks.filter((c) => c.verdict === "met").length;
