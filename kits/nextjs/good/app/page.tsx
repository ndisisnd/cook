import Image from 'next/image';
import Link from 'next/link';

export default function Home() {
  return (
    <main>
      <Image src="/logo.png" alt="Logo" width={120} height={40} />
      <Link href="/items/1">First item</Link>
    </main>
  );
}
