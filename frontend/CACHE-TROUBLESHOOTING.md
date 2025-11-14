# Cache Troubleshooting Guide

**Project**: CredentialMate Frontend  
**Purpose**: Fix IDE cache issues, TypeScript errors, and build problems  
**Last Updated**: 2025-11-05

---

## Quick Reference

| Problem | Solution | Time |
|---------|----------|------|
| IDE shows "missing component" but file exists | Level 1 (Quick Fix) | 2-3 min |
| TypeScript errors that don't match code | Level 1 (Quick Fix) | 2-3 min |
| Build passes but IDE still shows errors | Level 2 (Medium Fix) | 5-10 min |
| Persistent cache issues after Levels 1-2 | Level 3 (Nuclear Option) | 10-15 min |

---

## When Cache Issues Occur

Cache problems are common after:

- ✅ npm install or update
- ✅ Git branch switches
- ✅ Large refactoring
- ✅ IDE updates or restarts
- ✅ TypeScript version changes
- ✅ Next.js version updates
- ✅ Recent file moves or renames

---

## Level 1: Quick Fix (2-3 minutes)

**Use when**: IDE shows false errors, but build passes

### Method A: Using npm Script (Recommended)

```bash
cd frontend
npm run clear-cache
```

Then restart TypeScript server in IDE:
- Press `Ctrl+Shift+P`
- Type: `TypeScript: Restart TS Server`
- Press Enter

### Method B: Using PowerShell Script

```powershell
cd frontend
.\clear-cache.ps1
```

Then restart TypeScript server in IDE (same as Method A).

### Method C: Manual Steps

1. **Clear Next.js build cache**
   ```powershell
   cd frontend
   Remove-Item -Recurse -Force .next
   ```

2. **Clear TypeScript build cache**
   ```powershell
   Remove-Item -Force tsconfig.tsbuildinfo
   ```

3. **Restart TypeScript server in IDE**
   - `Ctrl+Shift+P` → "TypeScript: Restart TS Server"

4. **Verify**
   ```bash
   npm run type-check
   ```

---

## Level 2: Medium Fix (5-10 minutes)

**Use when**: Level 1 didn't work, or you want to clear all caches

### Steps

1. **Clear all caches using script**
   ```bash
   cd frontend
   npm run clear-cache
   ```

2. **Clear node_modules cache manually** (if script didn't cover it)
   ```powershell
   Remove-Item -Recurse -Force node_modules\.cache
   ```

3. **Rebuild project**
   ```bash
   npm run build
   ```

4. **Restart dev server**
   ```bash
   # Stop current dev server (Ctrl+C)
   npm run dev
   ```

5. **Restart TypeScript server in IDE**
   - `Ctrl+Shift+P` → "TypeScript: Restart TS Server"

---

## Level 3: Nuclear Option (10-15 minutes)

**Use when**: Levels 1-2 didn't resolve persistent issues

### Steps

1. **Stop all processes**
   - Stop dev server (`Ctrl+C`)
   - Close IDE (optional, but recommended)

2. **Clear all caches**
   ```powershell
   cd frontend
   Remove-Item -Recurse -Force .next -ErrorAction SilentlyContinue
   Remove-Item -Recurse -Force node_modules\.cache -ErrorAction SilentlyContinue
   Remove-Item -Force tsconfig.tsbuildinfo -ErrorAction SilentlyContinue
   ```

3. **Optional: Reinstall dependencies** (if still having issues)
   ```powershell
   Remove-Item -Recurse -Force node_modules
   npm install
   ```

4. **Rebuild project**
   ```bash
   npm run build
   ```

5. **Restart IDE**
   - Close and reopen Cursor/VSCode
   - Restart TypeScript server: `Ctrl+Shift+P` → "TypeScript: Restart TS Server"

6. **Verify**
   ```bash
   npm run type-check
   npm run build
   ```

---

## Available npm Scripts

The following scripts are available in `package.json`:

### `npm run clear-cache`
Clears Next.js, TypeScript, and node_modules caches.

**Usage**:
```bash
cd frontend
npm run clear-cache
```

**What it does**:
- Deletes `.next/` directory
- Deletes `tsconfig.tsbuildinfo`
- Deletes `node_modules/.cache/`

### `npm run clean`
Clears all caches and reinstalls dependencies.

**Usage**:
```bash
cd frontend
npm run clean
```

**What it does**:
- Runs `clear-cache`
- Runs `npm install`

**Use when**: You suspect corrupted node_modules or want a fresh install.

### `npm run dev:clean`
Clears caches and starts dev server with fresh build.

**Usage**:
```bash
cd frontend
npm run dev:clean
```

**What it does**:
- Runs `clear-cache`
- Starts `npm run dev`

**Use when**: Dev server has cache-related issues.

---

## PowerShell Script

A PowerShell script is available at `frontend/clear-cache.ps1`.

### Direct Usage

```powershell
cd frontend
.\clear-cache.ps1
```

### What It Does

1. Checks if running from correct directory
2. Clears `.next/` directory
3. Clears `tsconfig.tsbuildinfo`
4. Clears `node_modules/.cache/`
5. Provides next steps instructions

### Output Example

```
========================================
  CredentialMate Cache Clearing Tool
========================================

Level 1: Clearing Next.js build cache (.next/)...
  ✓ Next.js cache cleared
Level 1: Clearing TypeScript cache (tsconfig.tsbuildinfo)...
  ✓ TypeScript cache cleared
Level 2: Clearing node_modules cache...
  ✓ node_modules cache cleared

========================================
  Cache Clearing Complete!
========================================

Next Steps:
1. Restart TypeScript server in IDE:
   - Press Ctrl+Shift+P
   - Type: TypeScript: Restart TS Server
   - Press Enter
...
```

---

## Verification Steps

After clearing cache, verify everything works:

### 1. Type Check

```bash
cd frontend
npm run type-check
```

**Expected**: No TypeScript errors (or only real errors, not cache-related)

### 2. Build

```bash
npm run build
```

**Expected**: Build completes successfully

### 3. IDE Status

- Open any TypeScript file
- Check for red squiggles on imports
- Verify IntelliSense works

**Expected**: No false "missing module" errors

### 4. Dev Server

```bash
npm run dev
```

**Expected**: Server starts without cache errors

---

## Common Cache-Related Errors

### Error: "Cannot find module '@/components/ui/select'"

**Symptoms**:
- IDE shows red squiggles on import
- File exists and is correct
- Build passes

**Solution**: Level 1 (Quick Fix)

---

### Error: "TypeScript server crashed"

**Symptoms**:
- IDE shows "TypeScript server crashed"
- No IntelliSense available

**Solution**: 
1. Restart TypeScript server: `Ctrl+Shift+P` → "TypeScript: Restart TS Server"
2. If that doesn't work: Level 1 (Quick Fix)

---

### Error: "Build passes but IDE shows errors"

**Symptoms**:
- `npm run build` succeeds
- IDE still shows TypeScript errors
- Errors don't match actual code

**Solution**: Level 1 (Quick Fix)

---

### Error: "Module resolution failed"

**Symptoms**:
- Import statements don't resolve
- Path aliases (`@/`) not working in IDE
- Build works, IDE doesn't

**Solution**: Level 2 (Medium Fix)

---

## Troubleshooting Checklist

If cache clearing doesn't work, check:

- [ ] Are you in the correct directory? (`frontend/`)
- [ ] Is TypeScript server running? (Check IDE status bar)
- [ ] Did you restart TypeScript server after clearing cache?
- [ ] Are there any running processes locking files? (Stop dev server)
- [ ] Is `package.json` correct? (Check scripts exist)
- [ ] Is PowerShell execution policy blocking scripts? (Run: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`)

---

## Prevention Tips

1. **Restart TypeScript server after**:
   - Large refactoring
   - Adding new dependencies
   - Git branch switches

2. **Clear cache proactively**:
   - After npm install/update
   - When switching between branches frequently
   - After IDE updates

3. **Use git hooks** (optional):
   - Pre-commit: Clear cache before commits
   - Post-checkout: Clear cache after branch switches

---

## Related Documentation

- [ISSUE-005: False Positive Investigation](.orchestration/ISSUE-005-CURSOR-FALSE-POSITIVE.md)
- [Knowledge Base: IDE Cache Issues](.orchestration/KNOWLEDGE_BASE.md)
- [Investigation Report](CURSOR_AI_CALENDAR_INVESTIGATION_REPORT.md)

---

## Support

If cache issues persist after trying all levels:

1. Check `.orchestration/ISSUES_LOG.md` for similar issues
2. Document the issue in `.orchestration/ISSUES_LOG.md`
3. Ask Claude Code for backend-related issues
4. Ask user for IDE/environment-specific issues

---

**Last Updated**: 2025-11-05  
**Maintained By**: Cursor AI (Frontend Developer)

