import React from 'react';
import Link from 'next/link';
import { ArrowRight, CheckCircle2, FileText, Search } from 'lucide-react';

const PREVIEW_CANDIDATES = [
  {
    name: 'Elena Rostova',
    role: 'Senior Backend Engineer',
    experience: '6 yrs · Python, FastAPI, PostgreSQL',
    match: 94,
    status: 'Shortlisted',
    statusStyle: 'bg-[#168C83]/10 text-[#168C83] border-[#168C83]/20',
  },
  {
    name: 'Marcus Vance',
    role: 'Staff Product Designer',
    experience: '8 yrs · Design Systems, Figma, UX',
    match: 89,
    status: 'Interview',
    statusStyle: 'bg-[#14243A]/10 text-[#14243A] border-[#14243A]/20',
  },
  {
    name: 'Priya Nair',
    role: 'ML Platform Engineer',
    experience: '5 yrs · PyTorch, Docker, FAISS',
    match: 86,
    status: 'Screened',
    statusStyle: 'bg-[#F8F9F7] text-[#526174] border-[#E5E9ED]',
  },
];

export default function Hero() {
  return (
    <section className="bg-[#F8F9F7] border-b border-[#E5E9ED]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-20 lg:py-24">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-10 items-center">
          {/* Left Column: Copy & CTAs */}
          <div className="lg:col-span-5 space-y-6 text-left">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#168C83]">
              Built to simplify modern recruitment
            </p>

            <h1 className="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-tight text-[#14243A] leading-[1.15]">
              Find the right talent. Make better hiring decisions.
            </h1>

            <p className="text-base sm:text-lg text-[#526174] leading-relaxed max-w-xl">
              Talent-AI helps recruitment teams streamline resume screening, identify qualified candidates, and connect people with opportunities through intelligent recruitment workflows.
            </p>

            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 pt-2">
              <Link
                href="/register"
                className="inline-flex items-center justify-center gap-2 bg-[#168C83] hover:bg-[#12736B] text-white text-sm font-medium px-5 py-3 rounded-md transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#168C83] focus-visible:ring-offset-2"
              >
                Get Started
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href="#product"
                className="inline-flex items-center justify-center bg-white hover:bg-[#F8F9F7] text-[#202A35] border border-[#E5E9ED] text-sm font-medium px-5 py-3 rounded-md transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#14243A]"
              >
                Explore the Platform
              </Link>
            </div>
          </div>

          {/* Right Column: Realistic Recruitment Dashboard Preview */}
          <div className="lg:col-span-7">
            <div className="bg-white border border-[#E5E9ED] rounded-lg shadow-sm overflow-hidden">
              {/* Top Window Bar */}
              <div className="px-4 py-3 border-b border-[#E5E9ED] bg-[#F8F9F7] flex items-center justify-between gap-4">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-[#14243A]">
                    Senior Backend Engineer
                  </span>
                  <span className="text-[11px] text-[#697586] hidden sm:inline">
                    · Engineering · 24 Applicants
                  </span>
                </div>
                <div className="flex items-center gap-2 text-[11px] font-medium text-[#168C83] bg-[#168C83]/10 px-2.5 py-1 rounded">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Pipeline Active</span>
                </div>
              </div>

              {/* Pipeline Summary Strip */}
              <div className="grid grid-cols-4 border-b border-[#E5E9ED] divide-x divide-[#E5E9ED] bg-white text-left">
                {[
                  { label: 'Applied', count: '24' },
                  { label: 'Screened', count: '14' },
                  { label: 'Shortlisted', count: '6' },
                  { label: 'Interview', count: '3' },
                ].map((stage) => (
                  <div key={stage.label} className="px-3 sm:px-4 py-2.5">
                    <div className="text-[11px] text-[#697586]">{stage.label}</div>
                    <div className="text-sm sm:text-base font-semibold text-[#14243A] mt-0.5">
                      {stage.count}
                    </div>
                  </div>
                ))}
              </div>

              {/* Filter Bar */}
              <div className="px-4 py-2.5 border-b border-[#E5E9ED] flex items-center justify-between gap-3 bg-white">
                <div className="flex items-center gap-2 text-xs text-[#697586]">
                  <Search className="w-3.5 h-3.5" />
                  <span>Top matched candidates</span>
                </div>
                <span className="text-[11px] text-[#697586]">Sorted by Skill Match</span>
              </div>

              {/* Candidate List */}
              <div className="divide-y divide-[#E5E9ED]">
                {PREVIEW_CANDIDATES.map((candidate) => (
                  <div
                    key={candidate.name}
                    className="px-4 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-[#F8F9F7]/60 transition-colors"
                  >
                    <div className="flex items-start gap-3 text-left">
                      <div className="w-9 h-9 rounded-md bg-[#14243A] text-white text-xs font-semibold flex items-center justify-center flex-shrink-0">
                        {candidate.name
                          .split(' ')
                          .map((n) => n[0])
                          .join('')}
                      </div>
                      <div>
                        <div className="text-sm font-medium text-[#202A35]">
                          {candidate.name}
                        </div>
                        <div className="text-xs text-[#697586] mt-0.5">
                          {candidate.experience}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center justify-between sm:justify-end gap-4 pl-12 sm:pl-0">
                      <div className="text-left sm:text-right">
                        <div className="text-xs font-semibold text-[#14243A]">
                          {candidate.match}% Match
                        </div>
                        <div className="text-[11px] text-[#697586] flex items-center gap-1">
                          <FileText className="w-3 h-3" />
                          <span>Resume parsed</span>
                        </div>
                      </div>
                      <span
                        className={`text-[11px] font-medium px-2.5 py-1 rounded border ${candidate.statusStyle}`}
                      >
                        {candidate.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
