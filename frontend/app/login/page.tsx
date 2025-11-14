import { LoginForm } from "@/components/auth/login-form"
import { MockDataBanner } from "@/components/system/mock-data-banner"
import Link from "next/link"
import Image from "next/image"
import { Suspense } from "react"
import { Button } from "@/components/ui/button"

/**
 * Login page.
 *
 * Provides user authentication interface.
 */
export default function LoginPage() {
  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header Navigation */}
      <header className="border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 sticky top-0 z-50">
        <div className="container mx-auto px-4 py-4">
          <nav className="flex items-center justify-between">
            <Link href="/" className="flex items-center gap-3 h-12">
              <Image
                src="/credM-Kang-v4.png"
                alt="CredentialMate Logo"
                width={48}
                height={48}
                className="h-full w-auto object-contain"
                unoptimized
              />
              <Image
                src="/CredM-title.png"
                alt="CredentialMate"
                width={126}
                height={34}
                className="h-[70%] w-auto object-contain"
                unoptimized
              />
            </Link>
            <div className="flex items-center gap-4">
              <Button variant="ghost" asChild>
                <Link href="/">Home</Link>
              </Button>
              <Button variant="ghost" asChild>
                <Link href="/register">Sign Up</Link>
              </Button>
            </div>
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex items-center justify-center px-4 min-h-[calc(100vh-80px)]">
        <div className="w-full max-w-md">
          <div className="mb-4">
            <MockDataBanner />
          </div>
          <div className="mb-8 text-center">
            <h1 className="text-3xl font-bold shimmer-header-once">Welcome Back</h1>
            <p className="text-muted-foreground mt-2">
              Sign in to your CredentialMate account
            </p>
          </div>
          <Suspense fallback={<div>Loading...</div>}>
            <LoginForm />
          </Suspense>
          <p className="text-sm text-center text-muted-foreground mt-4">
            Don&apos;t have an account?{" "}
            <Link href="/register" className="text-primary hover:underline">
              Register here
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
