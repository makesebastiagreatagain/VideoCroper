import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'

const inter = Inter({
  subsets: ['latin'],
  display: 'swap',
  variable: '--font-inter',
})

export const metadata: Metadata = {
  title: 'ViralClips — Turn Any YouTube Video into 5 Viral Shorts',
  description:
    'Automatically detect the top 5 most engaging moments in any YouTube video and export them as perfect 9:16 vertical clips for TikTok, Instagram Reels, and YouTube Shorts.',
  keywords: ['youtube clips', 'shorts generator', 'tiktok clips', 'viral video', 'video cropper'],
  openGraph: {
    title: 'ViralClips — YouTube → Viral Shorts Generator',
    description: 'AI-powered engagement detection. 5 perfect vertical clips in minutes.',
    type: 'website',
  },
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="bg-surface text-white antialiased">{children}</body>
    </html>
  )
}
