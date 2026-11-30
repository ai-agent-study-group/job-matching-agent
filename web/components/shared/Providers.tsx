"use client";

import { useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

/**
 * 서버 데이터 캐싱(React Query) Provider로 감쌉니다. 루트 레이아웃에서 씁니다.
 * @param {object} props - 컴포넌트 props
 * @param {React.ReactNode} props.children - 감쌀 내용
 * @returns {JSX.Element} QueryClientProvider
 */
export const Providers = ({ children }: { children: React.ReactNode }) => {
  // 요청별 QueryClient (서버에서 상태 공유 방지)
  const [queryClient] = useState(() => new QueryClient());

  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};
