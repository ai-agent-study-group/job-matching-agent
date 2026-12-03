// API 스키마 타입 별칭을 한 곳에서 export. 생성물(api.generated.ts)에서 꺼내 쓰고, 아직 생성물에 없는 것만 손으로 적음
import type { components } from "./api.generated";

export type Profile = components["schemas"]["Profile-Output"];
export type JobPosting = components["schemas"]["JobPosting"];
/** POST /api/search 본문: 프로필 + 사용자 조건 (#79) */
export type JobSearch = components["schemas"]["JobSearch"];

// ponytail: #81 도메인 초안을 손으로 옮긴 타입. #81 merge 뒤 api.generated의 MatchResult로 바꿈
export type Check = {
  target: string;
  kind:
    | "requirement"
    | "nice_to_have"
    | "responsibility"
    | "skill"
    | "qualification"
    | "condition";
  verdict: "met" | "partial" | "unmet" | "unknown";
  evidence: string | null;
};

export type MatchResult = {
  source: string;
  posting_id: string;
  checks: Check[];
  /** 0~1. BE가 checks로 계산 */
  score: number;
};

/** 결과 화면 한 줄: 공고 요약 + 매칭 결과 */
export type Match = {
  posting: Pick<JobPosting, "source" | "id" | "company" | "title" | "location">;
  result: MatchResult;
};
