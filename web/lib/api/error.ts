// BE detail은 영어라 상태 코드로 한국어 문구를 고름 (BE: src/adapter/inbound/api/error.py · route.py)
const MESSAGES: Record<number, string> = {
  413: "파일은 5MB 이하만 올릴 수 있습니다.",
  415: "PDF · DOCX 파일만 올릴 수 있습니다. 파일 형식을 확인해 주세요.",
  // 파일이면 글을 뽑지 못한 경우(스캔본 · 암호 걸린 PDF 등)도 422
  422: "보낸 내용을 읽지 못했습니다. 글을 확인하거나, 글자를 복사할 수 있는 파일을 올려 주세요.",
  500: "서버 응답을 받지 못했습니다. 백엔드가 켜져 있는지 확인하고 다시 시도해 주세요.",
  502: "AI 처리 중 오류가 났습니다. 다시 시도해 주세요.",
  503: "AI 요청이 많아 처리하지 못했습니다. 잠시 뒤 다시 시도해 주세요.",
  504: "AI 응답이 너무 늦습니다. 잠시 뒤 다시 시도해 주세요.",
};

/**
 * 응답이 실패면 상태 코드에 맞는 한국어 문구로 에러를 던집니다.
 * @param {Response} res - fetch 응답
 * @returns {Promise<void>} 성공이면 그대로 끝남
 * @throws {Error} 응답이 실패일 때 화면에 띄울 문구
 */
export const throwIfFailed = async (res: Response) => {
  if (res.ok) return;
  // 코드를 같이 보여 줘야 BE 로그 · Swagger와 맞춰 보기 쉬움
  throw new Error(
    `${MESSAGES[res.status] ?? "요청에 실패했습니다."} (오류 코드 ${res.status})`,
  );
};
