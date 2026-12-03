/** 실패한 API 응답. 화면 문구는 domain/api-error.ts가 상태 코드로 고름 */
export class ApiError extends Error {
  constructor(readonly status: number) {
    super(`HTTP ${status}`);
    this.name = "ApiError";
  }
}

/**
 * 응답이 실패면 상태 코드를 담은 ApiError를 던집니다.
 * @param {Response} res - fetch 응답
 * @returns {Promise<void>} 성공이면 그대로 끝남
 * @throws {ApiError} 응답이 실패일 때
 */
export const throwIfFailed = async (res: Response) => {
  if (!res.ok) throw new ApiError(res.status);
};
