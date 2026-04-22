import Link from "next/link";

export function Navbar() {
  return (
    <nav className="border-b border-gray-200 dark:border-gray-700">
      <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
        <Link href="/" className="text-xl font-bold text-teal-600 dark:text-teal-400">
          MedCompare
        </Link>
        <div className="flex items-center gap-4">
          <Link href="/search" className="text-sm text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white">
            Search
          </Link>
          <button className="px-4 py-2 text-sm bg-teal-600 text-white rounded-lg hover:bg-teal-700">
            Login
          </button>
        </div>
      </div>
    </nav>
  );
}
