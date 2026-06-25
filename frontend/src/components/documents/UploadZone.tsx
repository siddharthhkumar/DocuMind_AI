"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileText, File, X, AlertCircle } from "lucide-react";
import { cn, formatFileSize } from "@/lib/utils";

interface UploadZoneProps {
  onUpload: (
    file: File,
    metadata: { title?: string; description?: string }
  ) => Promise<void>;
  isUploading: boolean;
  progress: number;
  error?: string | null;
}

const ACCEPTED_TYPES = {
  "application/pdf": [".pdf"],
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
  "text/plain": [".txt"],
};

function FilePreview({ file, onRemove }: { file: File; onRemove: () => void }) {
  const ext = file.name.split(".").pop()?.toLowerCase();
  const iconColors: Record<string, string> = {
    pdf: "text-red-500 dark:text-red-400",
    docx: "text-blue-500 dark:text-blue-400",
    txt: "text-slate-500 dark:text-slate-400",
  };

  return (
    <div className="flex items-center gap-3 rounded-xl border border-border bg-accent/40 px-4 py-3">
      <div className={cn("flex-shrink-0", iconColors[ext || ""] || "text-slate-400")}>
        <FileText className="h-8 w-8" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium text-foreground">{file.name}</p>
        <p className="text-xs text-muted-foreground">{formatFileSize(file.size)}</p>
      </div>
      <button
        onClick={onRemove}
        className="flex-shrink-0 rounded-lg p-1.5 text-muted-foreground hover:bg-accent hover:text-foreground transition-colors cursor-pointer"
      >
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}

export default function UploadZone({ onUpload, isUploading, progress, error }: UploadZoneProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setSelectedFile(acceptedFiles[0]);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: ACCEPTED_TYPES,
    maxFiles: 1,
    disabled: isUploading,
  });

  const handleUpload = async () => {
    if (!selectedFile) return;
    await onUpload(selectedFile, { title: selectedFile.name });
    if (!error) setSelectedFile(null);
  };

  return (
    <div className="space-y-4">
      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={cn(
          "relative cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-all duration-300",
          isDragActive && !isDragReject
            ? "border-primary bg-primary/5 scale-[1.01]"
            : isDragReject
            ? "border-destructive bg-destructive/5"
            : "border-border bg-card hover:border-primary/50 hover:bg-accent/40",
          isUploading && "pointer-events-none opacity-60"
        )}
      >
        <input {...getInputProps()} />

        {/* Gradient glow */}
        <div className="absolute inset-0 rounded-2xl bg-gradient-to-br from-primary/5 to-transparent pointer-events-none" />

        <div className="relative z-10 flex flex-col items-center gap-4">
          <div className={cn(
            "flex h-16 w-16 items-center justify-center rounded-2xl border transition-colors",
            isDragActive && !isDragReject
              ? "border-primary bg-primary/10"
              : "border-border bg-accent/40"
          )}>
            <Upload className={cn(
              "h-7 w-7 transition-colors",
              isDragActive && !isDragReject ? "text-primary" : "text-muted-foreground"
            )} />
          </div>

          <div>
            {isDragReject ? (
              <p className="text-sm font-medium text-destructive">File type not supported</p>
            ) : isDragActive ? (
              <p className="text-sm font-semibold text-primary">Drop to upload</p>
            ) : (
              <>
                <p className="text-sm font-semibold text-foreground">
                  Drop your document here
                </p>
                <p className="mt-1 text-xs text-muted-foreground">
                  or{" "}
                  <span className="text-primary hover:underline cursor-pointer">
                    browse files
                  </span>
                </p>
              </>
            )}
          </div>

          <div className="flex items-center gap-2">
            {["PDF", "DOCX", "TXT"].map((type) => (
              <span
                key={type}
                className="rounded-full border border-border bg-accent/60 px-2.5 py-0.5 text-[11px] font-medium text-muted-foreground"
              >
                {type}
              </span>
            ))}
            <span className="text-[11px] text-muted-foreground">· Max 50MB</span>
          </div>
        </div>
      </div>

      {/* Selected file preview */}
      {selectedFile && (
        <FilePreview
          file={selectedFile}
          onRemove={() => setSelectedFile(null)}
        />
      )}

      {/* Upload progress */}
      {isUploading && (
        <div className="space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="text-muted-foreground">Uploading...</span>
            <span className="text-primary font-medium">{progress}%</span>
          </div>
          <div className="h-1.5 w-full rounded-full bg-secondary overflow-hidden">
            <div
              className="h-full rounded-full bg-gradient-to-r from-primary to-indigo-500 transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-destructive/20 bg-destructive/10 px-4 py-3">
          <AlertCircle className="h-4 w-4 flex-shrink-0 text-destructive" />
          <p className="text-sm text-destructive">{error}</p>
        </div>
      )}

      {/* Upload button */}
      {selectedFile && !isUploading && (
        <button
          onClick={handleUpload}
          className="w-full rounded-xl bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground shadow-sm hover:bg-primary/95 hover:-translate-y-0.5 transition-all cursor-pointer"
        >
          Upload & Process Document
        </button>
      )}
    </div>
  );
}
