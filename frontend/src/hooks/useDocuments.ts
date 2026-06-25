"use client";

import { useCallback, useEffect, useState } from "react";
import { documentsApi } from "@/lib/api";
import type { DocumentMetadata, UploadState } from "@/types";
import { generateId } from "@/lib/utils";

interface UseDocumentsReturn {
  documents: DocumentMetadata[];
  total: number;
  isLoading: boolean;
  error: string | null;
  uploadState: UploadState;
  fetchDocuments: (page?: number) => Promise<void>;
  uploadDocument: (
    file: File,
    metadata?: { title?: string; description?: string; tags?: string[] }
  ) => Promise<DocumentMetadata | null>;
  deleteDocument: (id: string) => Promise<boolean>;
  renameDocument: (id: string, title: string) => Promise<boolean>;
  refreshDocument: (id: string) => Promise<void>;
}

export function useDocuments(autoFetch = true): UseDocumentsReturn {
  const [documents, setDocuments] = useState<DocumentMetadata[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploadState, setUploadState] = useState<UploadState>({
    isUploading: false,
    progress: 0,
    error: null,
  });

  const fetchDocuments = useCallback(async (page = 1) => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await documentsApi.list(page, 20);
      setDocuments(response.documents);
      setTotal(response.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents");
    } finally {
      setIsLoading(false);
    }
  }, []);

  const uploadDocument = useCallback(
    async (
      file: File,
      metadata: { title?: string; description?: string; tags?: string[] } = {}
    ): Promise<DocumentMetadata | null> => {
      setUploadState({ isUploading: true, progress: 0, error: null });
      try {
        const response = await documentsApi.upload(file, metadata, (event) => {
          if (event.total) {
            setUploadState((prev) => ({
              ...prev,
              progress: Math.round((event.loaded / event.total!) * 100),
            }));
          }
        });

        // Optimistically add to list
        setDocuments((prev) => [response.document, ...prev]);
        setTotal((prev) => prev + 1);
        setUploadState({ isUploading: false, progress: 100, error: null });

        return response.document;
      } catch (err) {
        const errMsg = err instanceof Error ? err.message : "Upload failed";
        setUploadState({ isUploading: false, progress: 0, error: errMsg });
        return null;
      }
    },
    []
  );

  const deleteDocument = useCallback(async (id: string): Promise<boolean> => {
    try {
      await documentsApi.delete(id);
      setDocuments((prev) => prev.filter((d) => d.id !== id));
      setTotal((prev) => Math.max(0, prev - 1));
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
      return false;
    }
  }, []);

  const renameDocument = useCallback(async (id: string, title: string): Promise<boolean> => {
    try {
      const updated = await documentsApi.rename(id, title);
      setDocuments((prev) => prev.map((d) => (d.id === id ? updated : d)));
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rename failed");
      return false;
    }
  }, []);

  const refreshDocument = useCallback(async (id: string) => {
    try {
      const updated = await documentsApi.get(id);
      setDocuments((prev) => prev.map((d) => (d.id === id ? updated : d)));
    } catch (_) {
      // silently ignore
    }
  }, []);

  useEffect(() => {
    if (autoFetch) fetchDocuments();
  }, [autoFetch, fetchDocuments]);

  return {
    documents,
    total,
    isLoading,
    error,
    uploadState,
    fetchDocuments,
    uploadDocument,
    deleteDocument,
    renameDocument,
    refreshDocument,
  };
}
