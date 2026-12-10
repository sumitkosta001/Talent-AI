'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { Menu, X } from 'lucide-react';
import Logo from '@/components/common/Logo';

const NAV_LINKS = [
  { label: 'Product', href: '#product' },
  { label: 'Solutions', href: '#solutions' },
  { label: 'How It Works', href: '#how-it-works' },
  { label: 'About', href: '#about' },
];

export default function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 border-b border-[#E5E9ED] bg-[#F8F9F7]/95 backdrop-blur-sm">
      <nav
        aria-label="Primary Navigation"
        className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-6"
      >
        <div className="flex items-center gap-10">
          <Link href="/" className="focus:outline-none focus-visible:ring-2 focus-visible:ring-[#168C83] rounded">
            <Logo />
          </Link>

          <div className="hidden md:flex items-center gap-7">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.label}
                href={item.href}
                className="text-sm font-medium text-[#526174] hover:text-[#14243A] transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#168C83] rounded px-1 py-1"
              >
                {item.label}
              </Link>
            ))}
          </div>
        </div>

        <div className="hidden md:flex items-center gap-3">
          <Link
            href="/login"
            className="text-sm font-medium text-[#202A35] hover:text-[#14243A] transition-colors px-3.5 py-2 rounded-md focus:outline-none focus-visible:ring-2 focus-visible:ring-[#168C83]"
          >
            Log In
          </Link>
          <Link
            href="/register"
            className="text-sm font-medium bg-[#14243A] text-white px-4 py-2 rounded-md hover:bg-[#1E3352] transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#168C83]"
          >
            Get Started
          </Link>
        </div>

        <button
          type="button"
          aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((prev) => !prev)}
          className="md:hidden p-2 rounded-md text-[#202A35] hover:bg-[#E5E9ED]/60 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#168C83]"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </nav>

      {mobileOpen && (
        <div className="md:hidden border-t border-[#E5E9ED] bg-white px-4 py-4 space-y-3">
          <div className="flex flex-col space-y-1">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.label}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="text-sm font-medium text-[#526174] hover:text-[#14243A] hover:bg-[#F8F9F7] px-3 py-2.5 rounded-md transition-colors"
              >
                {item.label}
              </Link>
            ))}
          </div>
          <div className="pt-3 border-t border-[#E5E9ED] flex flex-col gap-2">
            <Link
              href="/login"
              onClick={() => setMobileOpen(false)}
              className="text-center text-sm font-medium text-[#202A35] border border-[#E5E9ED] px-4 py-2.5 rounded-md hover:bg-[#F8F9F7] transition-colors"
            >
              Log In
            </Link>
            <Link
              href="/register"
              onClick={() => setMobileOpen(false)}
              className="text-center text-sm font-medium bg-[#14243A] text-white px-4 py-2.5 rounded-md hover:bg-[#1E3352] transition-colors"
            >
              Get Started
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
