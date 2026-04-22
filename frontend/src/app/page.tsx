import { SearchBar } from "@/components/SearchBar";

export default function Home() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[80vh] px-4">
      <h1 className="text-4xl md:text-5xl font-bold text-center text-gray-900 dark:text-white mb-4">
        Compare Medicine Prices
        <br />
        <span className="text-teal-600 dark:text-teal-400">Across India</span>
      </h1>
      <p className="text-lg text-gray-500 dark:text-gray-400 text-center mb-8 max-w-xl">
        Search 253,000+ medicines. Find cheaper generics. Check if your pharmacy
        is overcharging above NPPA ceiling prices.
      </p>
      <SearchBar />
      <div className="flex flex-wrap gap-2 mt-6 justify-center">
        {["Paracetamol", "Metformin", "Amoxicillin", "Atorvastatin", "Omeprazole"].map(
          (drug) => (
            <a
              key={drug}
              href={`/search?q=${drug}`}
              className="px-3 py-1 text-sm bg-gray-100 text-gray-600 rounded-full hover:bg-teal-50 hover:text-teal-700 dark:bg-gray-800 dark:text-gray-400 dark:hover:bg-teal-900 dark:hover:text-teal-300"
            >
              {drug}
            </a>
          )
        )}
      </div>
    </div>
  );
}
