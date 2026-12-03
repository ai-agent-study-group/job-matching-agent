import type { Profile } from "@/lib/api-types/schemas";
import { throwIfFailed } from "./error";

/**
 * 이력서(글 또는 PDF · DOCX 파일)를 `POST /api/profile`로 보내 프로필을 받습니다.
 * @param {string | File} resume - 이력서 글 또는 파일
 * @returns {Promise<Profile>} 뽑은 프로필
 * @throws {ApiError} 요청이 실패하면 상태 코드를 담아
 */
export const postProfile = async (resume: string | File): Promise<Profile> => {
  const body = new FormData();
  body.append("resume", resume);
  const res = await fetch("/api/profile", { method: "POST", body });
  await throwIfFailed(res);
  return res.json();
};
