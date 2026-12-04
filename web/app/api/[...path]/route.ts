import { NextResponse, type NextRequest } from "next/server";
import { withAuth } from "@workos-inc/authkit-nextjs";
import { fetchBackend } from "@/lib/backend";
import { isWorkosConfigured } from "@/lib/workos-env";

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

const FORWARD_REQUEST_HEADERS = ["content-type", "accept"] as const;
const FORWARD_RESPONSE_HEADERS = [
  "content-type",
  "www-authenticate",
  "cache-control",
  "content-disposition",
  "retry-after",
] as const;
const NULL_BODY_STATUSES = new Set([204, 205, 304]);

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
  if (path.some((segment) => !segment || segment === "." || segment === "..")) {
    return NextResponse.json({ detail: "Invalid API path" }, { status: 400 });
  }

  const encodedPath = path.map(encodeURIComponent).join("/");
  const targetPath = `/api/${encodedPath}${request.nextUrl.search}`;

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
      signal: request.signal,
      redirectOn401: false,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError") {
      return NextResponse.json(
        { detail: "Backend request timed out" },
        { status: 504 },
      );
    }
    if (request.signal.aborted) {
      return new NextResponse(null, { status: 499 });
    }
    console.error(`[api proxy] ${request.method} ${targetPath} failed`, error);
    return NextResponse.json(
      { detail: "Backend request failed" },
      { status: 502 },
    );
  }

  const responseHeaders = new Headers();
  for (const name of FORWARD_RESPONSE_HEADERS) {
    const value = upstream.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }

  // 비로그인 · 만료 세션의 401만 로그인 화면 이동 대상으로 표시 (토큰 불일치 401 왕복 방지)
  if (upstream.status === 401 && isWorkosConfigured()) {
    const { accessToken } = await withAuth();
    if (!accessToken) {
      responseHeaders.set("x-auth-action", "login");
    }
  }

  const body = NULL_BODY_STATUSES.has(upstream.status) ? null : upstream.body;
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
 * `/api/*` HEAD 요청을 백엔드로 전달합니다.
 * @param {NextRequest} request - 들어온 Next.js 요청
 * @param {RouteContext} context - 동적 경로 파라미터
 * @returns {Promise<NextResponse>} 백엔드 응답
 */
export const HEAD = (request: NextRequest, context: RouteContext) =>
  proxyBackend(request, context);

/**
 * `/api/*` POST 요청을 백엔드로 전달합니다.
 * @param {NextRequest} request - 들어온 Next.js 요청
 * @param {RouteContext} context - 동적 경로 파라미터
 * @returns {Promise<NextResponse>} 백엔드 응답
 */
export const POST = (request: NextRequest, context: RouteContext) =>
  proxyBackend(request, context);

/**
 * `/api/*` PUT 요청을 백엔드로 전달합니다.
 * @param {NextRequest} request - 들어온 Next.js 요청
 * @param {RouteContext} context - 동적 경로 파라미터
 * @returns {Promise<NextResponse>} 백엔드 응답
 */
export const PUT = (request: NextRequest, context: RouteContext) =>
  proxyBackend(request, context);

/**
 * `/api/*` PATCH 요청을 백엔드로 전달합니다.
 * @param {NextRequest} request - 들어온 Next.js 요청
 * @param {RouteContext} context - 동적 경로 파라미터
 * @returns {Promise<NextResponse>} 백엔드 응답
 */
export const PATCH = (request: NextRequest, context: RouteContext) =>
  proxyBackend(request, context);

/**
 * `/api/*` DELETE 요청을 백엔드로 전달합니다.
 * @param {NextRequest} request - 들어온 Next.js 요청
 * @param {RouteContext} context - 동적 경로 파라미터
 * @returns {Promise<NextResponse>} 백엔드 응답
 */
export const DELETE = (request: NextRequest, context: RouteContext) =>
  proxyBackend(request, context);
