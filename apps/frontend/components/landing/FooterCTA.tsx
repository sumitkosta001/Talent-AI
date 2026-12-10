import React from 'react';
import Link from 'next/link';
import { ArrowRight } from 'lucide-react';

export default function FooterCTA() {
  return (
    <section className="bg-[#14243A] text-white py-16 sm:py-20">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center space-y-5">
        <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight">
          Make your next hiring decision with confidence.
        </h2>
        <p className="text-sm sm:text-base text-[#CBD5E1] max-w-2xl mx-auto leading-relaxed">
          Bring candidates, recruiters, and intelligent recruitment workflows together with Talent-AI.
        </p>
        <div className="pt-2">
          <Link
            href="/register"
            className="inline-flex items-center justify-center gap-2 bg-[#168C83] hover:bg-[#12736B] text-white text-sm font-medium px-6 py-3 rounded-md transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-white"
          >
            Get Started Today
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>
    </section>
  );
}
