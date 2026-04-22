import Link from "next/link";
import PriceChart from "@/components/PriceChart";

interface PriceEntry {
  pharmacy_id: string;
  pharmacy_name: string;
  pharmacy_type: string;
  price: number;
  mrp: number | null;
  discount_pct: number | null;
  in_stock: boolean;
  source_url: string | null;
  scraped_at: string;
}

interface Alternative {
  id: string;
  canonical_name: string;
  manufacturer: string | null;
  lowest_price: number | null;
}

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost";

async function getDrugPrices(id: string) {
  try {
    const res = await fetch(`${API}/api/v1/drugs/${id}/prices`, { cache: "no-store" });
    return res.ok ? res.json() : null;
  } catch { return null; }
}

async function getAlternatives(id: string) {
  try {
    const res = await fetch(`${API}/api/v1/drugs/${id}/alternatives`, { cache: "no-store" });
    return res.ok ? res.json() : null;
  } catch { return null; }
}

export default async function DrugDetailPage({ params }: { params: { id: string } }) {
  const [priceData, altData] = await Promise.all([getDrugPrices(params.id), getAlternatives(params.id)]);
  const drug = priceData?.drug || altData?.drug;
  const prices = priceData?.prices || [];
  const alternatives = altData?.alternatives || [];
  const inStockPrices = prices.filter((p: PriceEntry) => p.in_stock);
  const outOfStockPrices = prices.filter((p: PriceEntry) => !p.in_stock);
  const cheapest = inStockPrices[0]?.price;
  const mostExpensive = inStockPrices[inStockPrices.length - 1]?.price;
  const savingsPct = cheapest && mostExpensive && mostExpensive > cheapest
    ? Math.round((1 - cheapest / mostExpensive) * 100) : 0;

  if (!drug) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-20 text-center">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Medicine not found</h1>
        <p className="text-gray-500 mt-2">This medicine may have been removed or the link is incorrect.</p>
        <Link href="/" className="inline-block mt-4 text-teal-600 hover:underline">← Search for medicines</Link>
      </div>
    );
  }

  const form = drug.dosage_form !== "other" ? drug.dosage_form : null;

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950">
      <div className="max-w-3xl mx-auto px-4 py-6">
        {/* Breadcrumb */}
        <nav className="text-sm text-gray-400 mb-4">
          <Link href="/" className="hover:text-teal-600">Home</Link>
          <span className="mx-1.5">›</span>
          <span className="text-gray-600 dark:text-gray-300">{drug.canonical_name}</span>
        </nav>

        {/* Drug Header */}
        <div className="bg-white dark:bg-gray-900 rounded-xl border border-gray-200 dark:border-gray-800 p-6 mb-4">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">{drug.canonical_name}</h1>

          {drug.salt_composition && (
            <p className="text-teal-700 dark:text-teal-400 mt-1 font-medium">{drug.salt_composition}</p>
          )}

          <div className="flex flex-wrap items-center gap-2 mt-3">
            {drug.is_generic && (
              <span className="px-2.5 py-1 text-xs font-medium bg-green-50 text-green-700 rounded-full border border-green-200 dark:bg-green-900/30 dark:text-green-400 dark:border-green-800">
                ✓ Generic
              </span>
            )}
            {form && (
              <span className="px-2.5 py-1 text-xs bg-gray-100 text-gray-600 rounded-full dark:bg-gray-800 dark:text-gray-400">
                {form}
              </span>
            )}
            {drug.strength && (
              <span className="px-2.5 py-1 text-xs bg-gray-100 text-gray-600 rounded-full dark:bg-gray-800 dark:text-gray-400">
                {drug.strength}
              </span>
            )}
          </div>

          {drug.manufacturer && (
            <p className="text-sm text-gray-500 mt-3">
              Manufactured by <span className="font-medium text-gray-700 dark:text-gray-300">{drug.manufacturer}</span>
            </p>
          )}

          {/* NPPA Ceiling Price */}
          {drug.dpco_scheduled && drug.nppa_ceiling_price && (
            <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg dark:bg-amber-900/20 dark:border-amber-800">
              <div className="flex items-center gap-2">
                <span className="text-amber-600 text-lg">⚖️</span>
                <div>
                  <p className="text-sm font-medium text-amber-800 dark:text-amber-300">
                    NPPA Ceiling Price: ₹{drug.nppa_ceiling_price}
                  </p>
                  <p className="text-xs text-amber-600 dark:text-amber-400">
                    Government-regulated maximum price under DPCO
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Price Comparison */}
        <div className="bg-white dark:bg-gray-900 rounded-xl border border-gray-200 dark:border-gray-800 p-6 mb-4">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              Price Comparison
            </h2>
            {inStockPrices.length > 1 && savingsPct > 0 && (
              <span className="px-3 py-1 text-sm font-medium bg-green-50 text-green-700 rounded-full border border-green-200 dark:bg-green-900/30 dark:text-green-400">
                Save up to {savingsPct}%
              </span>
            )}
          </div>

          {inStockPrices.length > 0 ? (
            <div className="space-y-3">
              {inStockPrices.map((p: PriceEntry, i: number) => (
                <div
                  key={i}
                  data-testid="price-row"
                  className={`p-4 rounded-xl border ${
                    i === 0
                      ? "border-green-300 bg-green-50/50 dark:border-green-700 dark:bg-green-900/10"
                      : "border-gray-200 dark:border-gray-700"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      {/* Pharmacy icon placeholder */}
                      <div className="w-10 h-10 rounded-lg bg-gray-100 dark:bg-gray-800 flex items-center justify-center text-lg font-bold text-gray-400">
                        {p.pharmacy_name[0]}
                      </div>
                      <div>
                        <div className="font-medium text-gray-900 dark:text-white flex items-center gap-2">
                          {p.pharmacy_name}
                          {i === 0 && inStockPrices.length > 1 && (
                            <span className="px-1.5 py-0.5 text-[10px] font-semibold bg-green-600 text-white rounded">
                              BEST PRICE
                            </span>
                          )}
                          {p.pharmacy_type === "government" && (
                            <span className="px-1.5 py-0.5 text-[10px] font-semibold bg-blue-100 text-blue-700 rounded dark:bg-blue-900 dark:text-blue-300">
                              GOVT
                            </span>
                          )}
                        </div>
                        <div className="text-xs text-gray-400 mt-0.5">
                          Updated {new Date(p.scraped_at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}
                          {drug.dpco_scheduled && drug.nppa_ceiling_price && p.price > drug.nppa_ceiling_price && (
                            <span className="ml-2 px-1.5 py-0.5 text-[10px] font-semibold bg-red-100 text-red-700 rounded dark:bg-red-900/30 dark:text-red-400">
                              ⚠️ Above NPPA ceiling (₹{drug.nppa_ceiling_price})
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="text-right flex items-center gap-4">
                      <div>
                        <div data-testid="price-value" className="text-xl font-bold text-gray-900 dark:text-white">
                          ₹{p.price}
                        </div>
                        {p.mrp && p.mrp > p.price && (
                          <div className="text-xs">
                            <span className="text-gray-400 line-through">₹{p.mrp}</span>
                            <span className="text-green-600 ml-1 font-medium">{p.discount_pct}% off</span>
                          </div>
                        )}
                      </div>
                      {p.source_url && (
                        <a
                          href={`${API}/api/v1/affiliate/click/${params.id}/${p.pharmacy_id}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="px-4 py-2 text-sm font-medium bg-teal-600 text-white rounded-lg hover:bg-teal-700 transition-colors shrink-0"
                        >
                          Buy →
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <p className="text-gray-400">No prices available yet</p>
              <p className="text-sm text-gray-400 mt-1">Prices are updated daily from online pharmacies</p>
            </div>
          )}

          {/* Out of stock section */}
          {outOfStockPrices.length > 0 && (
            <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
              <p className="text-xs font-medium text-gray-400 uppercase mb-2">Currently Unavailable</p>
              {outOfStockPrices.map((p: PriceEntry, i: number) => (
                <div key={i} className="flex items-center justify-between py-2 opacity-50">
                  <span className="text-sm text-gray-500">{p.pharmacy_name}</span>
                  <span className="text-sm text-gray-400 line-through">₹{p.price}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Price History Chart */}
        <PriceChart drugId={params.id} ceilingPrice={drug.dpco_scheduled ? drug.nppa_ceiling_price : null} />

        {/* Generic Alternatives */}
        {alternatives.length > 0 && (
          <div className="bg-white dark:bg-gray-900 rounded-xl border border-gray-200 dark:border-gray-800 p-6 mb-4">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-1">
              Generic Alternatives
            </h2>
            <p className="text-sm text-gray-500 mb-4">
              Same salt composition ({drug.salt_composition}) — {alternatives.length} alternatives found
            </p>

            <div className="space-y-2">
              {alternatives.slice(0, 10).map((alt: Alternative) => (
                <Link key={alt.id} href={`/drug/${alt.id}`}>
                  <div className="flex items-center justify-between p-3 rounded-lg border border-gray-100 hover:border-teal-200 hover:bg-teal-50/30 transition-all dark:border-gray-800 dark:hover:border-teal-800 dark:hover:bg-teal-900/10">
                    <div className="min-w-0 flex-1">
                      <span className="font-medium text-gray-900 dark:text-white text-sm">{alt.canonical_name}</span>
                      {alt.manufacturer && (
                        <span className="text-xs text-gray-400 ml-2">{alt.manufacturer}</span>
                      )}
                    </div>
                    <div className="text-right shrink-0 ml-4">
                      {alt.lowest_price != null ? (
                        <div>
                          <span className="font-semibold text-teal-700 dark:text-teal-400">₹{alt.lowest_price}</span>
                          {cheapest && alt.lowest_price < cheapest && (
                            <span className="text-xs text-green-600 ml-1">
                              Save {Math.round((1 - alt.lowest_price / cheapest) * 100)}%
                            </span>
                          )}
                        </div>
                      ) : (
                        <span className="text-xs text-gray-400">No price</span>
                      )}
                    </div>
                  </div>
                </Link>
              ))}
            </div>

            {alternatives.length > 10 && (
              <p className="text-sm text-teal-600 mt-3 text-center">
                + {alternatives.length - 10} more alternatives available
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
