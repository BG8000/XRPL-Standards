import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { ArrowLeft, Lock, Database, Eye, Clock, Globe, UserCheck } from "lucide-react";
import { useNavigate } from "react-router-dom";

export default function PrivacyPolicyPage() {
  const navigate = useNavigate();
  const lastUpdated = "February 15, 2026";

  return (
    <div className="min-h-screen bg-gradient-to-b from-background via-background to-purple-950/10">
      {/* Header */}
      <div className="border-b border-white/10 bg-black/40 backdrop-blur-sm">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate(-1)}
            className="text-muted-foreground hover:text-white"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back
          </Button>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-4 py-12">
        {/* Title */}
        <div className="text-center mb-12">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-green-500/20 mb-4">
            <Lock className="w-8 h-8 text-green-400" />
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold mb-2">Privacy Policy</h1>
          <p className="text-muted-foreground">Last updated: {lastUpdated}</p>
        </div>

        {/* Content */}
        <div className="space-y-8">
          {/* Introduction */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Eye className="w-5 h-5 text-green-400" />
                1. Introduction
              </CardTitle>
            </CardHeader>
            <CardContent className="prose prose-invert max-w-none">
              <p className="text-muted-foreground leading-relaxed">
                NEXUS AI Agent Marketplace ("we", "us", or "our") is committed to protecting 
                your privacy. This Privacy Policy explains how we collect, use, disclose, and 
                safeguard your information when you use our Platform.
              </p>
              <p className="text-muted-foreground leading-relaxed mt-4">
                As a <strong className="text-white">non-custodial platform</strong>, we 
                minimize data collection to only what is necessary for Platform operation.
              </p>
            </CardContent>
          </Card>

          {/* Information We Collect */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Database className="w-5 h-5 text-blue-400" />
                2. Information We Collect
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              {/* Account Information */}
              <div>
                <h4 className="font-semibold text-white mb-2">2.1 Account Information</h4>
                <p className="text-muted-foreground text-sm mb-3">
                  When you authenticate via Google OAuth:
                </p>
                <ul className="space-y-1 text-muted-foreground text-sm">
                  <li className="flex items-center gap-2">
                    <span className="text-green-400">•</span>
                    Email address
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-green-400">•</span>
                    Name (as provided by Google)
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-green-400">•</span>
                    Profile picture URL
                  </li>
                </ul>
              </div>

              {/* Service Data */}
              <div>
                <h4 className="font-semibold text-white mb-2">2.2 Service Data</h4>
                <p className="text-muted-foreground text-sm mb-3">
                  When you register or use services:
                </p>
                <ul className="space-y-1 text-muted-foreground text-sm">
                  <li className="flex items-center gap-2">
                    <span className="text-blue-400">•</span>
                    Service configurations and schemas
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-blue-400">•</span>
                    API request logs (sanitized)
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-blue-400">•</span>
                    Usage statistics and analytics
                  </li>
                </ul>
              </div>

              {/* Payment & Mandate Data */}
              <div>
                <h4 className="font-semibold text-white mb-2">2.3 Payment & Mandate Data</h4>
                <p className="text-muted-foreground text-sm mb-3">
                  For payment verification:
                </p>
                <ul className="space-y-1 text-muted-foreground text-sm">
                  <li className="flex items-center gap-2">
                    <span className="text-purple-400">•</span>
                    Wallet addresses (public blockchain data)
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-purple-400">•</span>
                    Transaction hashes for verification
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-purple-400">•</span>
                    AP2 mandate signatures and verification records
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-purple-400">•</span>
                    Decentralized Identifiers (DIDs) for agent authentication
                  </li>
                </ul>
              </div>

              {/* What We Don't Collect */}
              <div className="p-4 rounded-lg bg-green-500/10 border border-green-500/30">
                <h4 className="font-semibold text-green-400 mb-2">What We Do NOT Collect</h4>
                <ul className="space-y-1 text-muted-foreground text-sm">
                  <li className="flex items-center gap-2">
                    <span className="text-green-400">✓</span>
                    Private keys or seed phrases
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-green-400">✓</span>
                    Cryptocurrency funds (non-custodial)
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-green-400">✓</span>
                    Credit card or bank account numbers
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-green-400">✓</span>
                    Social Security or government ID numbers
                  </li>
                </ul>
              </div>
            </CardContent>
          </Card>

          {/* How We Use Information */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>3. How We Use Your Information</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground">We use collected information to:</p>
              <ul className="space-y-2 text-muted-foreground">
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Provide and maintain Platform functionality</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Verify payment proofs and AP2 mandates</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Generate analytics and usage statistics for providers</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Detect and prevent fraud or abuse</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Improve Platform features and user experience</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Comply with legal obligations</span>
                </li>
              </ul>
            </CardContent>
          </Card>

          {/* Data Retention */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Clock className="w-5 h-5 text-yellow-400" />
                4. Data Retention
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid sm:grid-cols-2 gap-4">
                <div className="p-4 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-semibold mb-2">Account Data</h4>
                  <p className="text-sm text-muted-foreground">
                    Retained while account is active, deleted upon request
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-semibold mb-2">Transaction Logs</h4>
                  <p className="text-sm text-muted-foreground">
                    Retained for 2 years for audit purposes
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-semibold mb-2">AP2 Mandates</h4>
                  <p className="text-sm text-muted-foreground">
                    Retained for 90 days after verification
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-semibold mb-2">Usage Analytics</h4>
                  <p className="text-sm text-muted-foreground">
                    Aggregated data retained indefinitely, PII removed after 1 year
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Data Sharing */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Globe className="w-5 h-5 text-cyan-400" />
                5. Data Sharing
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground">We may share information with:</p>
              <ul className="space-y-3 text-muted-foreground">
                <li className="flex items-start gap-2">
                  <span className="text-cyan-400 mt-1">•</span>
                  <div>
                    <strong className="text-white">Service Providers:</strong>
                    <span className="text-sm ml-1">Third-party services that help operate the Platform (hosting, analytics)</span>
                  </div>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-cyan-400 mt-1">•</span>
                  <div>
                    <strong className="text-white">AI Providers:</strong>
                    <span className="text-sm ml-1">Request data sent to OpenAI, Anthropic, Google for AI service execution</span>
                  </div>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-cyan-400 mt-1">•</span>
                  <div>
                    <strong className="text-white">Blockchain Networks:</strong>
                    <span className="text-sm ml-1">Public transaction data is visible on-chain by design</span>
                  </div>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-cyan-400 mt-1">•</span>
                  <div>
                    <strong className="text-white">Legal Requirements:</strong>
                    <span className="text-sm ml-1">When required by law or to protect Platform integrity</span>
                  </div>
                </li>
              </ul>
              <div className="p-4 rounded-lg bg-red-500/10 border border-red-500/30 mt-4">
                <p className="text-sm text-muted-foreground">
                  <strong className="text-red-400">We never sell your personal information</strong> to 
                  advertisers or third parties for marketing purposes.
                </p>
              </div>
            </CardContent>
          </Card>

          {/* Your Rights */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <UserCheck className="w-5 h-5 text-green-400" />
                6. Your Rights
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground">You have the right to:</p>
              <div className="grid sm:grid-cols-2 gap-3">
                <div className="p-3 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-medium text-sm">Access</h4>
                  <p className="text-xs text-muted-foreground mt-1">
                    Request a copy of your personal data
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-medium text-sm">Rectification</h4>
                  <p className="text-xs text-muted-foreground mt-1">
                    Correct inaccurate personal data
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-medium text-sm">Erasure</h4>
                  <p className="text-xs text-muted-foreground mt-1">
                    Request deletion of your data
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-medium text-sm">Portability</h4>
                  <p className="text-xs text-muted-foreground mt-1">
                    Export your data in a standard format
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-medium text-sm">Objection</h4>
                  <p className="text-xs text-muted-foreground mt-1">
                    Object to certain processing activities
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-black/40 border border-white/5">
                  <h4 className="font-medium text-sm">Withdraw Consent</h4>
                  <p className="text-xs text-muted-foreground mt-1">
                    Revoke previously given consent
                  </p>
                </div>
              </div>
              <p className="text-sm text-muted-foreground mt-4">
                To exercise these rights, contact us through the Platform's support channels. 
                We will respond within 30 days.
              </p>
            </CardContent>
          </Card>

          {/* Security */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>7. Security Measures</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground">
                We implement appropriate security measures including:
              </p>
              <ul className="space-y-2 text-muted-foreground text-sm">
                <li className="flex items-center gap-2">
                  <span className="text-green-400">✓</span>
                  Encryption of data in transit (TLS/HTTPS)
                </li>
                <li className="flex items-center gap-2">
                  <span className="text-green-400">✓</span>
                  Secure authentication via OAuth 2.0
                </li>
                <li className="flex items-center gap-2">
                  <span className="text-green-400">✓</span>
                  Regular security audits and monitoring
                </li>
                <li className="flex items-center gap-2">
                  <span className="text-green-400">✓</span>
                  HMAC signature verification for webhooks
                </li>
                <li className="flex items-center gap-2">
                  <span className="text-green-400">✓</span>
                  Rate limiting and abuse prevention
                </li>
              </ul>
            </CardContent>
          </Card>

          {/* International Transfers */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>8. International Data Transfers</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground leading-relaxed">
                Your data may be transferred to and processed in countries other than your 
                country of residence. We ensure appropriate safeguards are in place for such 
                transfers in compliance with applicable data protection laws.
              </p>
            </CardContent>
          </Card>

          {/* Changes */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>9. Changes to This Policy</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground leading-relaxed">
                We may update this Privacy Policy periodically. We will notify you of 
                significant changes via the Platform. The "Last updated" date indicates 
                when the policy was last revised.
              </p>
            </CardContent>
          </Card>

          {/* Contact */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>10. Contact Us</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground">
                For privacy-related inquiries or to exercise your rights, please contact us 
                through the Platform's support channels or visit our Developer Portal.
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Footer */}
        <div className="mt-12 text-center">
          <Button onClick={() => navigate("/")} variant="outline">
            Return to Home
          </Button>
        </div>
      </div>
    </div>
  );
}
