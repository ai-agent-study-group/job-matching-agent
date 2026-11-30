import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { withAuth } from "@workos-inc/authkit-nextjs";
import { AuthKitProvider } from "@workos-inc/authkit-nextjs/components";
import { SITE_DESCRIPTION, SITE_NAME, SITE_URL } from "@/constants/site";
import { Providers } from "@/components/shared/Providers";
import { SiteHeader } from "@/components/layout/SiteHeader";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans" });

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: SITE_NAME,
    template: `%s · ${SITE_NAME}`,
  },
  description: SITE_DESCRIPTION,
  openGraph: {
    type: "website",
    siteName: SITE_NAME,
    title: SITE_NAME,
    description: SITE_DESCRIPTION,
    url: SITE_URL,
  },
  twitter: {
    card: "summary_large_image",
    title: SITE_NAME,
    description: SITE_DESCRIPTION,
  },
};

/**
 * 인증 컨텍스트 · 헤더 · 푸터 · Provider로 모든 페이지를 감쌉니다.
 * @param {object} props - 레이아웃 props
 * @param {React.ReactNode} props.children - 페이지 내용
 * @returns {Promise<JSX.Element>} 루트 레이아웃
 */
export default async function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const auth = await withAuth();
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  const { accessToken, ...initialAuth } = auth;

  return (
    // 브라우저 확장(LanguageTool 등)이 html에 속성을 붙여 생기는 hydration 경고를 끔
    <html lang="ko" suppressHydrationWarning>
      <body className={`${inter.variable} font-sans antialiased`}>
        <AuthKitProvider initialAuth={initialAuth}>
          <a
            href="#main"
            className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-card focus:p-4"
          >
            본문으로 건너뛰기
          </a>
          <SiteHeader userEmail={auth.user?.email} />
          <Providers>{children}</Providers>
          <footer className="page-shell mt-16 flex flex-wrap justify-between gap-3 border-t border-border py-7 text-xs leading-6 text-muted-foreground">
            <span>{SITE_NAME} · 채용공고와 이력서를 한국어로 매칭.</span>
            <span>학습용 데모 · 일반 정보 안내</span>
          </footer>
        </AuthKitProvider>
      </body>
    </html>
  );
}
