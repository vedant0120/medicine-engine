export interface DrugSearchResult {
  id: string;
  canonical_name: string;
  brand_name: string | null;
  salt_composition: string | null;
  dosage_form: string | null;
  strength: string | null;
  manufacturer: string | null;
  is_generic: boolean;
  dpco_scheduled: boolean;
  lowest_price: number | null;
  highlight: Record<string, string>[] | null;
}

export interface SearchResponse {
  results: DrugSearchResult[];
  total: number;
  page: number;
  facets: Record<string, unknown>[] | null;
}

export interface AutocompleteItem {
  id: string;
  name: string;
  brand: string | null;
  dosage_form: string | null;
  strength: string | null;
  highlight: string;
}

export interface AutocompleteResponse {
  suggestions: AutocompleteItem[];
}
