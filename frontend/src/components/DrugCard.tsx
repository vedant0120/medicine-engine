import Link from "next/link";

interface DrugSearchResult {
  id: string;
  canonical_name: string;
  brand_name: string | null;
  salt_composition: string;
  dosage_form: string;
  strength: string | null;
  manufacturer: string | null;
  is_generic: boolean;
  dpco_scheduled: boolean;
  lowest_price: number | null;
}

export default function DrugCard({ drug }: { drug: DrugSearchResult }) {
  const form = drug.dosage_form !== "other" ? drug.dosage_form : null;

  return (
    <Link href={`/drug/${drug.id}`}>
      <div className="group p-4 border border-gray-200 rounded-xl hover:border-teal-300 hover:shadow-md transition-all bg-white dark:bg-gray-900 dark:border-gray-700 dark:hover:border-teal-600">
        <div className="flex justify-between items-start gap-4">
          {/* Left: Drug info */}
          <div className="flex-1 min-w-0">
            {/* Drug name */}
            <h3 className="font-semibold text-gray-900 dark:text-white text-base leading-tight truncate group-hover:text-teal-700 dark:group-hover:text-teal-400">
              {drug.canonical_name}
            </h3>

            {/* Salt composition */}
            {drug.salt_composition && (
              <p className="text-sm text-gray-500 dark:text-gray-400 mt-0.5 truncate">
                {drug.salt_composition}
              </p>
            )}

            {/* Metadata row */}
            <div className="flex flex-wrap items-center gap-1.5 mt-2">
              {drug.is_generic && (
                <span className="px-2 py-0.5 text-[11px] font-medium bg-green-50 text-green-700 rounded-full border border-green-200 dark:bg-green-900/30 dark:text-green-400 dark:border-green-800">
                  Generic
                </span>
              )}
              {drug.dpco_scheduled && (
                <span className="px-2 py-0.5 text-[11px] font-medium bg-amber-50 text-amber-700 rounded-full border border-amber-200 dark:bg-amber-900/30 dark:text-amber-400 dark:border-amber-800">
                  DPCO
                </span>
              )}
              {form && (
                <span className="px-2 py-0.5 text-[11px] text-gray-500 bg-gray-50 rounded-full border border-gray-200 dark:bg-gray-800 dark:text-gray-400 dark:border-gray-700">
                  {form}
                </span>
              )}
              {drug.strength && (
                <span className="px-2 py-0.5 text-[11px] text-gray-500 bg-gray-50 rounded-full border border-gray-200 dark:bg-gray-800 dark:text-gray-400 dark:border-gray-700">
                  {drug.strength}
                </span>
              )}
            </div>

            {/* Manufacturer */}
            {drug.manufacturer && (
              <p className="text-xs text-gray-400 dark:text-gray-500 mt-1.5">
                {drug.manufacturer}
              </p>
            )}
          </div>

          {/* Right: Price */}
          <div className="text-right shrink-0">
            {drug.lowest_price != null ? (
              <>
                <div className="text-lg font-bold text-teal-700 dark:text-teal-400">
                  ₹{drug.lowest_price}
                </div>
                <div className="text-[11px] text-gray-400">lowest price</div>
              </>
            ) : (
              <div className="text-sm text-gray-400 italic">No price yet</div>
            )}
          </div>
        </div>
      </div>
    </Link>
  );
}
