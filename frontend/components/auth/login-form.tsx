"use client"

import { useState, useEffect } from "react"
import { useSearchParams } from "next/navigation"
import { useAuth } from "@/hooks/use-auth"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { ErrorDisplay } from "@/components/ui/loading"
import { Badge } from "@/components/ui/badge"
import { Eye, EyeOff } from "lucide-react"
import { isClient } from "@/lib/utils"
import Link from "next/link"

/**
 * Login form component.
 *
 * Handles user authentication with email and password.
 */
export function LoginForm() {
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [showPassword, setShowPassword] = useState(false)
  const { login, isLoggingIn, loginError } = useAuth()
  const searchParams = useSearchParams()
  const registered = searchParams?.get("registered") === "true"
  const sessionExpired = searchParams?.get("reason") === "session_expired"
  const authRequired = searchParams?.get("reason") === "auth_required"

  useEffect(() => {
    // Clear params after showing message
    if ((registered || sessionExpired || authRequired) && isClient()) {
      const url = new URL(window.location.href)
      url.searchParams.delete("registered")
      url.searchParams.delete("reason")
      window.history.replaceState({}, "", url.toString())
    }
  }, [registered, sessionExpired, authRequired])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    login({ email, password })
  }

  return (
    <Card className="w-full max-w-md">
      <CardHeader>
        <CardTitle>Login</CardTitle>
        <CardDescription>
          Enter your credentials to access your account
        </CardDescription>
      </CardHeader>
      <CardContent>
        {registered && (
          <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-md">
            <p className="text-sm text-green-800">
              <Badge className="bg-green-100 text-green-800 mr-2">Success</Badge>
              Registration successful! Please login with your credentials.
            </p>
          </div>
        )}
        {sessionExpired && (
          <div className="mb-4 p-3 bg-yellow-50 border border-yellow-200 rounded-md">
            <p className="text-sm text-yellow-800">
              <Badge className="bg-yellow-100 text-yellow-800 mr-2">Session Expired</Badge>
              Your session has expired. Please log in again to continue.
            </p>
          </div>
        )}
        {authRequired && (
          <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-md">
            <p className="text-sm text-blue-800">
              <Badge className="bg-blue-100 text-blue-800 mr-2">Authentication Required</Badge>
              Please log in to access this page.
            </p>
          </div>
        )}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              disabled={isLoggingIn}
              autoComplete="email"
            />
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <Label htmlFor="password">Password</Label>
              <Link
                href="/forgot-password"
                className="text-sm text-primary hover:underline"
              >
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <Input
                id="password"
                type={showPassword ? "text" : "password"}
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                disabled={isLoggingIn}
                autoComplete="current-password"
                className="pr-10"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-700"
                tabIndex={-1}
              >
                {showPassword ? (
                  <EyeOff className="h-4 w-4" />
                ) : (
                  <Eye className="h-4 w-4" />
                )}
              </button>
            </div>
          </div>

          {loginError && (
            <ErrorDisplay
              error={
                loginError instanceof Error
                  ? loginError.message
                  : "Failed to login"
              }
            />
          )}

          <Button type="submit" className="w-full" disabled={isLoggingIn}>
            {isLoggingIn ? "Logging in..." : "Login"}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}
