"use client"

import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"
import { cn } from "@/lib/utils"

/**
 * Renders markdown content with GitHub Flavored Markdown support.
 *
 * @param content - Markdown string to render
 * @param className - Additional CSS classes
 */
export function MarkdownRenderer({
  content,
  className,
}: {
  content: string
  className?: string
}) {
  return (
    <div
      className={cn(
        "prose prose-sm max-w-none dark:prose-invert",
        "prose-headings:font-semibold",
        "prose-h1:text-2xl prose-h2:text-xl prose-h3:text-lg",
        "prose-a:text-blue-600 prose-a:no-underline hover:prose-a:underline",
        "prose-table:border prose-table:border-gray-300",
        "prose-th:bg-gray-100 prose-th:font-semibold prose-th:p-2",
        "prose-td:border prose-td:border-gray-200 prose-td:p-2",
        className
      )}
    >
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
    </div>
  )
}
