import { NextResponse, type NextRequest } from "next/server";
import { fetchBackend } from "@/lib/backend";

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

const FORWARD_REQUEST_HEADERS = ["content-type", "accept"] as const;
const FORWARD_RESPONSE_HEADERS = ["content-type", "www-authenticate"] as const;

/**
 * 브라우저의 `/api/*` 요청을 `fetchBackend()`로 넘겨 WorkOS 토큰을 붙여 백엔드에 전달합니다.
 * @param {NextRequest} request - 들어온 Next.js 요청
 * @param {RouteContext} context - 동적 경로 파라미터 (`path` 세그먼트 배열)
 * @returns {Promise<NextResponse>} 백엔드 응답 또는 프록시 오류 응답
 */
const proxyBackend = async (
  request: NextRequest,
  { params }: RouteContext,
): Promise<NextResponse> => {
  const { path } = await params;
  const targetPath = `/api/${path.join("/")}${request.nextUrl.search}`;

  const requestHeaders = new Headers();
  for (const name of FORWARD_REQUEST_HEADERS) {
    const value = request.headers.get(name);
    if (value) requestHeaders.set(name, value);
  }

  const hasBody = request.method !== "GET" && request.method !== "HEAD";
  const rawBody = hasBody ? await request.arrayBuffer() : null;

  let upstream: Response;
  try {
    upstream = await fetchBackend(targetPath, {
      method: request.method,
      headers: requestHeaders,
      body: rawBody && rawBody.byteLength > 0 ? rawBody : undefined,
      redirectOn401: false,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError") {
      return NextResponse.json(
        { detail: "Backend request timed out" },
        { status: 504 },
      );
    }
    return NextResponse.json(
      { detail: "Backend request failed" },
      { status: 500 },
    );
  }

  const responseHeaders = new Headers();
  for (const name of FORWARD_RESPONSE_HEADERS) {
    const value = upstream.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }

  const body = await upstream.text();
  return new NextResponse(body, {
    status: upstream.status,
    headers: responseHeaders,
  });
};

/**
 * `/api/*` GET 요청을 백엔드로 전달합니다.
 * @param {NextRequest} request - 들어온 Next.js 요청
 * @param {RouteContext} context - 동적 경로 파라미터
 * @returns {Promise<NextResponse>} 백엔드 응답
 */
export const GET = (request: NextRequest, context: RouteContext) =>
  proxyBackend(request, context);

/**
 * `/api/*` POST 요청을 백엔드로 전달합니다.
 * @param {NextRequest} request - 들어온 Next.js 요청
 * @param {RouteContext} context - 동적 경로 파라미터
 * @returns {Promise<NextResponse>} 백엔드 응답
 */
export const POST = (request: NextRequest, context: RouteContext) =>
  proxyBackend(request, context);
