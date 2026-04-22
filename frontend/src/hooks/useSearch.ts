"use client";

import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { AutocompleteResponse } from "@/types/drug";

export function useSearch(query: string) {
  const [debouncedQuery, setDebouncedQuery] = useState(query);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQuery(query), 300);
    return () => clearTimeout(timer);
  }, [query]);

  const { data, isLoading } = useQuery<AutocompleteResponse>({
    queryKey: ["autocomplete", debouncedQuery],
    queryFn: async () => {
      const res = await api.get("/api/v1/search/autocomplete", {
        params: { q: debouncedQuery },
      });
      return res.data;
    },
    enabled: debouncedQuery.length >= 2,
    staleTime: 5 * 60 * 1000,
  });

  return {
    suggestions: data?.suggestions ?? [],
    isLoading,
  };
}
