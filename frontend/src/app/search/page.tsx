import DrugCard from "@/components/DrugCard";
import Link from "next/link";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost";

async function searchDrugs(q: string, page: number, dosageForm?: string) {
  try {
    let url = `${API}/api/v1/search?q=${encodeURIComponent(q)}&limit=20&page=${page}`;
    if (dosageForm) url += `&dosage_form=${encodeURIComponent(dosageForm)}`;
    const res = await fetch(url, { cache: "no-store" });
    if (!res.ok) return null;
    return res.json();
  } catch { return null; }
}

const DOSAGE_FORMS = [
  { value: "", label: "All" },
  { value: "tablet", label: "Tablet" },
  { value: "capsule", label: "Capsule" },
  { value: "syrup", label: "Syrup" },
  { value: "injection", label: "Injection" },
  { value: "suspension", label: "Suspension" },
  { value: "drops", label: "Drops" },
  { value: "cream", label: "Cream" },
];

export default async function SearchPage({ searchParams }: { searchParams: { q?: string; page?: string; form?: string } }) {
  const query = searchParams.q || "";
  const page = parseInt(searchParams.page || "1", 10);
  const dosageForm = searchParams.form || "";
  const data = query ? await searchDrugs(query, page, dosageForm || undefined) : null;
  const totalPages = data ? Math.ceil(data.total / 20) : 0;

  function filterUrl(form: string) {
    const params = new URLSearchParams();
    if (query) params.set("q", query);
    if (form) params.set("form", form);
    return `/search?${params.toString()}`;
  }

  function pageUrl(p: number) {
    const params = new URLSearchParams();
    if (query) params.set("q", query);
    if (dosageForm) params.set("form", dosageForm);
    params.set("page", String(p));
    return `/search?${params.toString()}`;
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950">
      <div className="max-w-3xl mx-auto px-4 py-6">
        {!query ? (
          <div className="text-center py-20">
            <h2 className="text-xl font-semibold text-gray-700 dark:text-gray-300">Search for medicines</h2>
            <p className="text-gray-400 mt-2">Compare prices across pharmacies and find cheaper alternatives</p>
          </div>
        ) : !data || data.results.length === 0 ? (
          <div className="text-center py-20">
            <h2 className="text-xl font-semibold text-gray-700 dark:text-gray-300">No results for &ldquo;{query}&rdquo;</h2>
            <p className="text-gray-400 mt-2">Try a different spelling or search by salt composition</p>
          </div>
        ) : (
          <>
            {/* Results header */}
            <div className="flex items-center justify-between mb-3">
              <p className="text-sm text-gray-500 dark:text-gray-400">
                <span className="font-medium text-gray-700 dark:text-gray-300">{data.total.toLocaleString()}</span> results for &ldquo;{query}&rdquo;
              </p>
            </div>

            {/* Dosage form filter pills */}
            <div className="flex flex-wrap gap-2 mb-4">
              {DOSAGE_FORMS.map(f => (
                <Link
                  key={f.value}
                  href={filterUrl(f.value)}
                  className={`px-3 py-1.5 text-xs rounded-full border transition-colors ${
                    dosageForm === f.value || (!dosageForm && !f.value)
                      ? "bg-teal-600 text-white border-teal-600"
                      : "bg-white text-gray-600 border-gray-200 hover:border-teal-300 dark:bg-gray-900 dark:text-gray-400 dark:border-gray-700"
                  }`}
                >
                  {f.label}
                </Link>
              ))}
            </div>

            {/* Results list */}
            <div className="space-y-3">
              {data.results.map((drug: Record<string, unknown>) => (
                <DrugCard key={drug.id as string} drug={drug as never} />
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-center gap-2 mt-8">
                {page > 1 && (
                  <Link href={pageUrl(page - 1)} className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-100 dark:border-gray-600 dark:hover:bg-gray-800">
                    ← Previous
                  </Link>
                )}
                {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                  const p = page <= 3 ? i + 1 : page + i - 2;
                  if (p < 1 || p > totalPages) return null;
                  return (
                    <Link
                      key={p}
                      href={pageUrl(p)}
                      className={`w-10 h-10 flex items-center justify-center text-sm rounded-lg ${
                        p === page
                          ? "bg-teal-600 text-white font-medium"
                          : "border border-gray-300 hover:bg-gray-100 dark:border-gray-600 dark:hover:bg-gray-800"
                      }`}
                    >
                      {p}
                    </Link>
                  );
                })}
                {page < totalPages && (
                  <Link href={pageUrl(page + 1)} className="px-4 py-2 text-sm border border-gray-300 rounded-lg hover:bg-gray-100 dark:border-gray-600 dark:hover:bg-gray-800">
                    Next →
                  </Link>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
