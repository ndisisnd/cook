import type { ReactNode } from 'react';
import { SiteNav } from '@/components/SiteNav';

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <SiteNav />
        {children}
      </body>
    </html>
  );
}
