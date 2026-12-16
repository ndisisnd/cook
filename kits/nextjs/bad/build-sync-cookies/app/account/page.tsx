// expect: build sync-request-api
import { cookies } from 'next/headers';

export default function AccountPage() {
  const theme = cookies().get('theme')?.value ?? 'light';
  return <p>Theme {theme}</p>;
}
