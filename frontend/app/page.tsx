"use client"

import Link from "next/link"
import Image from "next/image"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import {
  FileCheck,
  Brain,
  Bell,
  BarChart3,
  Upload,
  Shield,
  CheckCircle2,
  Calendar,
  Users,
  TrendingUp,
  ChevronRight
} from "lucide-react"

/**
 * CredentialMate Landing Page
 *
 * Beautiful marketing landing page with hero, features, pricing, and CTA sections
 */
export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-subtle">
      {/* Header */}
      <header className="border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 sticky top-0 z-50">
        <div className="container mx-auto px-4 py-4">
          <nav className="flex items-center justify-between">
            <div className="flex items-center gap-3 h-12">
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
            </div>
            <div className="hidden md:flex items-center gap-6">
              <a href="#about" className="text-foreground/70 hover:text-foreground transition-colors">About</a>
              <a href="#features" className="text-foreground/70 hover:text-foreground transition-colors">Features</a>
              <a href="#how-it-works" className="text-foreground/70 hover:text-foreground transition-colors">How It Works</a>
              <a href="#pricing" className="text-foreground/70 hover:text-foreground transition-colors">Pricing</a>
              <Button variant="ghost" asChild>
                <Link href="/login">Log In</Link>
              </Button>
              <Button className="bg-gradient-primary hover:opacity-90 shadow-primary" asChild>
                <Link href="/register">Get Started</Link>
              </Button>
            </div>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative min-h-[85vh] flex flex-col items-center justify-center bg-gradient-to-br from-teal-50 to-cyan-50 pt-2">
        {/* Background Image */}
        <div className="absolute inset-0 z-0">
          <Image
            src="/Kangaroo-Hero.png"
            alt="CredentialMate Team"
            fill
            className="object-cover"
            unoptimized
            priority
          />
          {/* Overlay for better text readability */}
          <div className="absolute inset-0 bg-white/60"></div>
        </div>

        {/* Content */}
        <div className="relative z-10 container mx-auto px-4 flex flex-col items-center justify-center">
          {/* Center content */}
          <div className="space-y-4 text-center max-w-4xl mx-auto">
            <h1 className="text-5xl md:text-7xl font-bold leading-tight shimmer-header-once">
              Simplify CME & License Compliance
            </h1>
            <p className="text-xl md:text-2xl text-foreground/80 max-w-2xl mx-auto">
              Stay Renewed, Stay Ready. CredentialMate uses AI to track CME, DEA, and license renewals so you never fall behind.
            </p>
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
              <Button size="lg" className="bg-gradient-primary hover:opacity-90 shadow-primary text-lg px-8" asChild>
                <Link href="/register">
                  Sign Up as Provider
                </Link>
              </Button>
              <Button size="lg" className="bg-gradient-primary hover:opacity-90 shadow-primary text-lg px-8" asChild>
                <Link href="/register">Request Admin Demo</Link>
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* About Us */}
      <section id="about" className="py-20 bg-background/50">
        <div className="container mx-auto px-4">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4 shimmer-header-once">About CredentialMate</h2>
            <p className="text-xl text-muted-foreground max-w-3xl mx-auto">
              Transforming healthcare compliance through intelligent automation and unwavering dedication to provider success
            </p>
          </div>

          {/* Mission Statement */}
          <div className="max-w-4xl mx-auto mb-16">
            <Card className="p-8 bg-gradient-overlay border-primary/10">
              <h3 className="text-2xl font-bold mb-4 text-center">Our Mission</h3>
              <p className="text-lg text-muted-foreground leading-relaxed">
                At CredentialMate, we believe healthcare providers should focus on patient care, not paperwork.
                Founded in 2023 by a team of healthcare administrators and AI engineers, we witnessed firsthand
                the overwhelming burden of credential management that pulls physicians away from their calling.
                Our mission is simple yet profound: eliminate the administrative complexity of professional
                compliance so medical professionals can dedicate their energy where it matters most—improving
                patient outcomes and advancing medical knowledge.
              </p>
            </Card>
          </div>

          {/* Values */}
          <div className="mb-16">
            <h3 className="text-3xl font-bold text-center mb-12 shimmer-header-once">Our Core Values</h3>
            <div className="grid md:grid-cols-3 gap-8">
              <Card className="p-6 bg-gradient-overlay border-primary/10 hover:shadow-lg transition-shadow">
                <div className="w-16 h-16 mb-4 rounded-xl bg-gradient-primary flex items-center justify-center shadow-primary">
                  <Shield className="w-8 h-8 text-primary-foreground" />
                </div>
                <h4 className="text-xl font-bold mb-3">Trust & Security</h4>
                <p className="text-muted-foreground">
                  We treat your credentials with the highest level of security and confidentiality.
                  HIPAA compliance isn't just a checkbox—it's our foundation. Every document, every
                  data point, every notification is protected by enterprise-grade encryption and
                  rigorous access controls.
                </p>
              </Card>
              <Card className="p-6 bg-gradient-overlay border-primary/10 hover:shadow-lg transition-shadow">
                <div className="w-16 h-16 mb-4 rounded-xl bg-gradient-primary flex items-center justify-center shadow-primary">
                  <Brain className="w-8 h-8 text-primary-foreground" />
                </div>
                <h4 className="text-xl font-bold mb-3">Innovation Excellence</h4>
                <p className="text-muted-foreground">
                  We leverage cutting-edge AI and machine learning to continuously improve our
                  document parsing accuracy and prediction models. Our engineering team pushes
                  boundaries daily, turning complex compliance requirements into intuitive,
                  automated workflows.
                </p>
              </Card>
              <Card className="p-6 bg-gradient-overlay border-primary/10 hover:shadow-lg transition-shadow">
                <div className="w-16 h-16 mb-4 rounded-xl bg-gradient-primary flex items-center justify-center shadow-primary">
                  <Users className="w-8 h-8 text-primary-foreground" />
                </div>
                <h4 className="text-xl font-bold mb-3">Provider-First Approach</h4>
                <p className="text-muted-foreground">
                  Every feature we build starts with provider feedback. Our support team includes
                  former healthcare administrators who understand your challenges intimately. We're
                  not just a software company—we're your partners in compliance success.
                </p>
              </Card>
            </div>
          </div>

        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-20 bg-background">
        <div className="container mx-auto px-4">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4 shimmer-header-once">How It Works</h2>
            <p className="text-xl text-muted-foreground">Four simple steps to compliance peace of mind</p>
          </div>
          <div className="grid md:grid-cols-4 gap-8 max-w-5xl mx-auto">
            {[
              { icon: Upload, title: "Upload", desc: "Drop your certificates and documents" },
              { icon: Brain, title: "AI Reads", desc: "Automatically extracts key details" },
              { icon: BarChart3, title: "Tracks", desc: "Monitors all your compliance requirements" },
              { icon: Bell, title: "Notifies", desc: "Alerts you before deadlines" }
            ].map((step, i) => (
              <div key={i} className="relative">
                <Card className="p-6 text-center hover:shadow-lg transition-shadow bg-gradient-overlay border-primary/10">
                  <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-gradient-primary flex items-center justify-center shadow-primary">
                    <step.icon className="w-8 h-8 text-primary-foreground" />
                  </div>
                  <h3 className="font-semibold text-lg mb-2">{step.title}</h3>
                  <p className="text-muted-foreground text-sm">{step.desc}</p>
                </Card>
                {i < 3 && (
                  <ChevronRight className="hidden md:block absolute top-1/2 -right-4 transform -translate-y-1/2 text-primary/30 w-8 h-8" />
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-20">
        <div className="container mx-auto px-4">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4 shimmer-header-once">Powerful Features</h2>
            <p className="text-xl text-muted-foreground">Everything you need to stay compliant</p>
          </div>
          <div className="grid md:grid-cols-3 gap-8 max-w-6xl mx-auto">
            {[
              {
                icon: Brain,
                title: "AI Document Parsing",
                desc: "Automatically extract expiration dates, CME hours, topics, and licensing details from any certificate."
              },
              {
                icon: Calendar,
                title: "Countdown Tracker",
                desc: "Visual countdown timers for all renewals with 90/60/30-day alerts to keep you ahead of deadlines."
              },
              {
                icon: BarChart3,
                title: "Compliance Analytics",
                desc: "Track CME progress by category, identify gaps, and get AI-powered recommendations."
              },
              {
                icon: Bell,
                title: "Smart Notifications",
                desc: "Email, in-app, and optional SMS alerts ensure you never miss a critical deadline."
              },
              {
                icon: Users,
                title: "Admin Dashboard",
                desc: "Manage entire teams with roll-up views, compliance reports, and drill-down capabilities."
              },
              {
                icon: Shield,
                title: "HIPAA Secure",
                desc: "Enterprise-grade encryption and HIPAA-compliant data storage for peace of mind."
              }
            ].map((feature, i) => (
              <Card key={i} className="p-6 hover:shadow-lg transition-all hover:scale-105 bg-gradient-overlay border-primary/10">
                <div className="w-12 h-12 mb-4 rounded-xl bg-gradient-primary flex items-center justify-center shadow-primary">
                  <feature.icon className="w-6 h-6 text-primary-foreground" />
                </div>
                <h3 className="font-semibold text-lg mb-2">{feature.title}</h3>
                <p className="text-muted-foreground text-sm">{feature.desc}</p>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="py-20 bg-background/50">
        <div className="container mx-auto px-4">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4 shimmer-header-once">Simple, Transparent Pricing</h2>
            <p className="text-xl text-muted-foreground">Choose the plan that fits your needs</p>
          </div>
          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            {[
              {
                name: "Individual",
                price: "$29",
                period: "per month",
                features: [
                  "1 Provider Account",
                  "Unlimited Document Uploads",
                  "AI Parsing & Tracking",
                  "Email & In-App Alerts",
                  "Gap Analysis",
                  "Mobile App Access"
                ],
                cta: "Start Free Trial",
                popular: false
              },
              {
                name: "Team",
                price: "$99",
                period: "per month",
                features: [
                  "Up to 10 Providers",
                  "Admin Dashboard",
                  "Compliance Reports",
                  "Team Analytics",
                  "Priority Support",
                  "API Access",
                  "Custom Integrations"
                ],
                cta: "Start Free Trial",
                popular: true
              },
              {
                name: "Enterprise",
                price: "Custom",
                period: "pricing",
                features: [
                  "Unlimited Providers",
                  "Dedicated Account Manager",
                  "Advanced Analytics",
                  "SSO & SAML",
                  "SLA Guarantee",
                  "Custom Workflows",
                  "White-Label Options"
                ],
                cta: "Contact Sales",
                popular: false
              }
            ].map((plan, i) => (
              <Card key={i} className={`p-8 relative ${plan.popular ? 'border-primary shadow-primary scale-105' : 'border-border'}`}>
                {plan.popular && (
                  <Badge className="absolute -top-3 left-1/2 transform -translate-x-1/2 bg-gradient-primary">
                    Most Popular
                  </Badge>
                )}
                <div className="text-center mb-6">
                  <h3 className="text-2xl font-bold mb-2 text-deep-teal">{plan.name}</h3>
                  <div className="mb-4">
                    <span className="text-4xl font-bold">{plan.price}</span>
                    <span className="text-muted-foreground ml-2">{plan.period}</span>
                  </div>
                </div>
                <ul className="space-y-3 mb-8">
                  {plan.features.map((feature, j) => (
                    <li key={j} className="flex items-start gap-2">
                      <CheckCircle2 className="w-5 h-5 text-success mt-0.5 flex-shrink-0" />
                      <span className="text-sm">{feature}</span>
                    </li>
                  ))}
                </ul>
                <Button className={`w-full ${plan.popular ? 'bg-gradient-primary shadow-primary' : ''}`} asChild>
                  <Link href="/register">{plan.cta}</Link>
                </Button>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Security Footer */}
      <section className="py-12 bg-background border-t border-border">
        <div className="container mx-auto px-4">
          <div className="flex flex-col md:flex-row items-center justify-between gap-8">
            <div className="flex items-center gap-8">
              <div className="flex items-center gap-2">
                <Shield className="w-5 h-5 text-primary" />
                <span className="text-sm font-medium">HIPAA Compliant</span>
              </div>
              <div className="flex items-center gap-2">
                <Shield className="w-5 h-5 text-primary" />
                <span className="text-sm font-medium">256-bit Encryption</span>
              </div>
              <div className="flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-primary" />
                <span className="text-sm font-medium">99.9% Uptime SLA</span>
              </div>
            </div>
            <div className="text-sm text-muted-foreground">
              © 2025 CredentialMate. All rights reserved.
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
