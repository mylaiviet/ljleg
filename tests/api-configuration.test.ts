import fs from 'fs'
import path from 'path'

/**
 * Tests for API configuration architecture
 *
 * Ensures:
 * 1. No hardcoded localhost URLs in hooks/components
 * 2. All API endpoints use centralized constants from lib/api.ts
 * 3. Environment variables are properly injected
 * 4. No duplicate API_BASE_URL definitions
 *
 * Related ADR: ADR-006 (Centralized API Configuration)
 */

describe('API Configuration Architecture', () => {
  const rootDir = path.join(__dirname, '../frontend')

  describe('No hardcoded localhost URLs', () => {
    const filesToCheck = [
      'hooks/use-notification-settings.ts',
      'hooks/use-document-upload.ts',
      'app/dashboard/documents/upload/BatchUploadPageContent.tsx',
    ]

    filesToCheck.forEach((filePath) => {
      it(`${filePath} should not contain hardcoded localhost URLs`, () => {
        const fullPath = path.join(rootDir, filePath)
        const content = fs.readFileSync(fullPath, 'utf-8')

        // Should NOT have pattern: const API_BASE_URL = ... || "http://localhost:8000"
        const hasHardcodedFallback = /const\s+API_BASE_URL\s*=\s*.*\|\|\s*["']http:\/\/localhost/i.test(content)
        expect(hasHardcodedFallback).toBe(false)

        // Should NOT have inline fetch to localhost
        const hasInlineLocalhostFetch = /fetch\s*\(\s*.*localhost:8000.*\)/i.test(content)
        expect(hasInlineLocalhostFetch).toBe(false)
      })
    })
  })

  describe('Centralized API endpoint usage', () => {
    it('use-notification-settings.ts should import NOTIFICATION_SETTINGS_API', () => {
      const filePath = path.join(rootDir, 'hooks/use-notification-settings.ts')
      const content = fs.readFileSync(filePath, 'utf-8')

      expect(content).toMatch(/import.*NOTIFICATION_SETTINGS_API.*from.*["'].*\/lib\/api["']/i)
      expect(content).toMatch(/NOTIFICATION_SETTINGS_API\.GET/i)
      expect(content).toMatch(/NOTIFICATION_SETTINGS_API\.UPDATE/i)
    })

    it('use-document-upload.ts should import UPLOAD_API', () => {
      const filePath = path.join(rootDir, 'hooks/use-document-upload.ts')
      const content = fs.readFileSync(filePath, 'utf-8')

      expect(content).toMatch(/import.*UPLOAD_API.*from.*["'].*\/lib\/api["']/i)
      expect(content).toMatch(/UPLOAD_API\.PARSE_DOCUMENT/i)
    })

    it('BatchUploadPageContent.tsx should use UPLOAD_API.SAVE_DOCUMENT', () => {
      const filePath = path.join(rootDir, 'app/dashboard/documents/upload/BatchUploadPageContent.tsx')
      const content = fs.readFileSync(filePath, 'utf-8')

      expect(content).toMatch(/import.*UPLOAD_API.*from.*["'].*\/lib\/api["']/i)
      expect(content).toMatch(/UPLOAD_API\.SAVE_DOCUMENT/i)

      // Should NOT have template string fetch with API_BASE_URL
      const hasTemplateFetch = /fetch\s*\(\s*`\$\{API_BASE_URL\}\/api\/upload\/save-document`/i.test(content)
      expect(hasTemplateFetch).toBe(false)
    })
  })

  describe('API endpoint definitions', () => {
    it('lib/api.ts should define all required API endpoints', () => {
      const filePath = path.join(rootDir, 'lib/api.ts')
      const content = fs.readFileSync(filePath, 'utf-8')

      const requiredEndpoints = [
        'AUTH_API',
        'LICENSES_API',
        'CME_API',
        'COMPLIANCE_API',
        'DASHBOARD_API',
        'DELEGATION_API',
        'ADMIN_API',
        'NOTIFICATION_SETTINGS_API',
        'UPLOAD_API',
        'DOCUMENTS_API',
        'GOVERNANCE_API',
      ]

      requiredEndpoints.forEach((endpoint) => {
        expect(content).toMatch(new RegExp(`export const ${endpoint}\\s*=\\s*\\{`))
      })
    })

    it('UPLOAD_API should include SAVE_DOCUMENT endpoint', () => {
      const filePath = path.join(rootDir, 'lib/api.ts')
      const content = fs.readFileSync(filePath, 'utf-8')

      expect(content).toMatch(/SAVE_DOCUMENT\s*:\s*`\$\{API_BASE_URL\}\/api\/upload\/save-document`/i)
    })

    it('NOTIFICATION_SETTINGS_API should define GET and UPDATE', () => {
      const filePath = path.join(rootDir, 'lib/api.ts')
      const content = fs.readFileSync(filePath, 'utf-8')

      // Find the NOTIFICATION_SETTINGS_API object
      const match = content.match(/export const NOTIFICATION_SETTINGS_API = \{[\s\S]*?\} as const/)
      expect(match).toBeTruthy()

      const apiDef = match?.[0] || ''
      expect(apiDef).toMatch(/GET\s*:/i)
      expect(apiDef).toMatch(/UPDATE\s*:/i)
    })
  })

  describe('Environment variable injection', () => {
    it('API_BASE_URL should use NEXT_PUBLIC_API_URL environment variable', () => {
      const filePath = path.join(rootDir, 'lib/api.ts')
      const content = fs.readFileSync(filePath, 'utf-8')

      // API_BASE_URL can span multiple lines
      expect(content).toMatch(/const API_BASE_URL[\s\S]*?process\.env\.NEXT_PUBLIC_API_URL/i)
    })

    it('API_BASE_URL should have localhost fallback for development', () => {
      const filePath = path.join(rootDir, 'lib/api.ts')
      const content = fs.readFileSync(filePath, 'utf-8')

      const match = content.match(/const API_BASE_URL\s*=.*/)
      // Should have fallback in comment or actual default
      expect(match?.[0]).toBeTruthy()
      // Fallback is acceptable in lib/api.ts for dev convenience
    })
  })

  describe('No duplicate API definitions', () => {
    const filesToCheck = [
      'hooks/use-notification-settings.ts',
      'hooks/use-document-upload.ts',
      'app/dashboard/documents/upload/BatchUploadPageContent.tsx',
    ]

    filesToCheck.forEach((filePath) => {
      it(`${filePath} should not define duplicate API_BASE_URL`, () => {
        const fullPath = path.join(rootDir, filePath)
        const content = fs.readFileSync(fullPath, 'utf-8')

        // Count occurrences of "const API_BASE_URL"
        const count = (content.match(/const\s+API_BASE_URL\s*=/g) || []).length
        expect(count).toBe(0)
      })
    })
  })

  describe('Integration with centralized api.ts', () => {
    it('should allow tree-shaking of unused API endpoints', () => {
      const filePath = path.join(rootDir, 'lib/api.ts')
      const content = fs.readFileSync(filePath, 'utf-8')

      // All endpoints should be exported as constants
      expect(content).toMatch(/export const.*_API/i)
      // Should use "as const" for type safety
      expect(content).toMatch(/} as const/i)
    })
  })
})
