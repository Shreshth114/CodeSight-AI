# CodeSight AI - Layout Reference

## Page Structure

### Complete Layout Flow

```
┌─────────────────────────────────────────────────────────┐
│                    THEME TOGGLE (Fixed)                  │
│                         🌙/☀️                            │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                                                          │
│                    HERO SECTION                          │
│              (Gradient Background)                       │
│                                                          │
│              🔍 CodeSight AI                             │
│                                                          │
│    Understand any GitHub repository instantly with AI    │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │ [https://github.com/owner/repo] [Analyze]     │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                                                          │
│                  RESULTS CONTAINER                       │
│              (Clean Background)                          │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │         REPOSITORY HEADER                       │    │
│  │    owner/repository    [View on GitHub →]      │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │  📋 Project Summary                            │    │
│  │  ─────────────────────────────────────────     │    │
│  │  Content here...                               │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │  🛠️ Tech Stack                                 │    │
│  │  ─────────────────────────────────────────     │    │
│  │  [⚡Python] [⚡Flask] [⚡SQLite]               │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │  📁 Folder Map                                 │    │
│  │  ─────────────────────────────────────────     │    │
│  │  📁 src - Source code                          │    │
│  │  📁 tests - Unit tests                         │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │  🚀 Entry Point                                │    │
│  │  ─────────────────────────────────────────     │    │
│  │  🚀 app.py                                     │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │  🔄 Execution Flow                             │    │
│  │  ─────────────────────────────────────────     │    │
│  │  Content here...                               │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │  📖 Recommended Files to Read First            │    │
│  │  ─────────────────────────────────────────     │    │
│  │  📄 app.py                                     │    │
│  │  📄 config.py                                  │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
│  ┌────────────────────────────────────────────────┐    │
│  │  ⚙️ Setup Instructions                         │    │
│  │  ─────────────────────────────────────────     │    │
│  │  Content here...                               │    │
│  └────────────────────────────────────────────────┘    │
│                                                          │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                       FOOTER                             │
│     Built with AWS Bedrock, Lambda, and GitHub API      │
└─────────────────────────────────────────────────────────┘
```

## Spacing Breakdown

### Vertical Spacing
```
Hero Section
  ↓ 0px (no gap - results container has own padding)
Results Container (40px top padding)
  ↓ 32px (repo header margin)
Repository Header
  ↓ 48px (section spacing)
Section 1
  ↓ 48px (section spacing)
Section 2
  ↓ 48px (section spacing)
Section 3
  ↓ 48px (section spacing)
...
  ↓ 0px (last section has no bottom margin)
Results Container (40px bottom padding)
  ↓ 0px (no gap)
Footer (40px padding)
```

### Horizontal Spacing
```
Desktop (> 768px):
├─ Container: max-width 1000px, centered
├─ Hero content: max-width 700px, centered
├─ Results content: max-width 960px, centered
└─ Side padding: 20px

Mobile (≤ 768px):
├─ Container: full width
├─ Hero content: full width
├─ Results content: full width
└─ Side padding: 16-20px
```

## Component Dimensions

### Hero Section
```
Desktop:
- Padding: 60px 20px 80px
- Title: 3.5rem
- Subtitle: 1.35rem
- Input container: max-width 700px

Mobile:
- Padding: 40px 20px 60px
- Title: 2.5rem
- Subtitle: 1.1rem
- Input container: full width
```

### Section Cards
```
Desktop:
- Padding: 32px
- Border radius: 16px
- Margin bottom: 48px
- Shadow: 0 4px 16px rgba(0,0,0,0.12)

Mobile:
- Padding: 24px
- Border radius: 16px
- Margin bottom: 32px
- Shadow: same
```

### Repository Header
```
Desktop:
- Padding: 24px 32px
- Margin: 0 20px 32px
- Border radius: 16px

Mobile:
- Padding: 20px
- Margin: 0 16px 24px
- Border radius: 16px
- Flex direction: column
```

## Color Zones

### Light Mode
```
┌─────────────────────────────────────┐
│ Hero: Purple Gradient               │ #667eea → #764ba2
│ - Text: White                       │ #ffffff
│ - Input: White/Translucent          │ rgba(255,255,255,0.95)
└─────────────────────────────────────┘
┌─────────────────────────────────────┐
│ Results: Light Gray                 │ #f5f7fa
│ - Cards: White                      │ #ffffff
│ - Text: Dark Gray                   │ #2d3748
│ - Borders: Light Gray               │ #e2e8f0
└─────────────────────────────────────┘
┌─────────────────────────────────────┐
│ Footer: Light Gray                  │ #f5f7fa
│ - Text: Muted Gray                  │ #718096 (70% opacity)
└─────────────────────────────────────┘
```

### Dark Mode
```
┌─────────────────────────────────────┐
│ Hero: Dark Purple Gradient          │ #4c51bf → #553c9a
│ - Text: White                       │ #f7fafc
│ - Input: White/Translucent          │ rgba(255,255,255,0.95)
└─────────────────────────────────────┘
┌─────────────────────────────────────┐
│ Results: Dark Gray                  │ #1a202c
│ - Cards: Medium Dark Gray           │ #2d3748
│ - Text: Off White                   │ #f7fafc
│ - Borders: Medium Gray              │ #4a5568
└─────────────────────────────────────┘
┌─────────────────────────────────────┐
│ Footer: Dark Gray                   │ #1a202c
│ - Text: Muted Light Gray            │ #a0aec0 (70% opacity)
└─────────────────────────────────────┘
```

## Interactive States

### Hover Effects

**Folder Cards:**
```
Normal:     [Card at baseline]
Hover:      [Card lifted 3px up] + enhanced shadow
```

**Tech Badges:**
```
Normal:     [Badge at baseline]
Hover:      [Badge lifted 2px up + scaled 1.05x] + enhanced shadow
```

**Buttons:**
```
Normal:     [Button at baseline]
Hover:      [Button lifted 3px up] + enhanced shadow
Active:     [Button lifted 1px up]
```

**Section Cards:**
```
Normal:     shadow-md (0 4px 16px)
Hover:      shadow-lg (0 10px 40px)
```

## Responsive Breakpoints

### Desktop (> 768px)
- Full layout with side margins
- Horizontal form layout
- Larger text sizes
- More generous spacing

### Mobile (≤ 768px)
- Full-width layout
- Vertical form layout
- Smaller text sizes
- Reduced spacing
- Stacked repository header

## Z-Index Layers

```
Layer 3: Theme Toggle (z-index: 1000)
Layer 2: Repository Header (z-index: auto)
Layer 1: Section Cards (z-index: auto)
Layer 0: Background (z-index: auto)
```

## Animation Timing

```
Transitions:     0.3s ease
Hover effects:   0.3s ease
Theme switch:    0.3s ease
Scroll:          smooth (browser default)
Float animation: 3s ease-in-out infinite
```

## Accessibility Zones

### Keyboard Navigation Order
```
1. Theme Toggle
2. Repository Input
3. Analyze Button
4. Repository Link (when visible)
5. Section content (in order)
```

### Focus Indicators
- Input: Glow effect (box-shadow)
- Button: Glow effect (box-shadow)
- Links: Outline (browser default)
- Theme toggle: Outline (browser default)

## Content Hierarchy

### Typography Scale
```
Hero Title:      3.5rem (56px) - Bold 800
Hero Subtitle:   1.35rem (21.6px) - Regular 400
Section Heading: 1.6rem (25.6px) - Bold 700
Body Text:       1.1rem (17.6px) - Regular 400
Small Text:      0.9rem (14.4px) - Regular 400
```

### Visual Weight
```
Highest:  Hero Title + Icon
High:     Section Headings
Medium:   Repository Header
Normal:   Body Content
Low:      Footer Text
```

## Grid System

### Container Widths
```
Hero content:     max-width: 700px
Results content:  max-width: 960px
Page container:   max-width: 1000px
```

### Alignment
```
Hero:             center
Results:          center
Footer:           center
Section content:  left
```

## Shadow Hierarchy

```
Level 1 (sm):  0 2px 8px rgba(0,0,0,0.08)
Level 2 (md):  0 4px 16px rgba(0,0,0,0.12)
Level 3 (lg):  0 10px 40px rgba(0,0,0,0.15)

Usage:
- sm: Small elements (badges, folder items)
- md: Section cards, buttons
- lg: Repository header, hover states
```

## Border Radius Scale

```
Small:   8px  (links, small buttons)
Medium:  12px (inputs, badges)
Large:   16px (section cards, repo header)
Round:   50%  (theme toggle)
Pill:    24px (tech badges)
```

This layout reference provides a complete visual guide to the CodeSight AI interface structure and spacing system.
