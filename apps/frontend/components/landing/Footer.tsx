import React from 'react';
import Link from 'next/link';
import Logo from '@/components/common/Logo';

export default function Footer() {
  return (
    <footer id="about" className="bg-white border-t border-[#E5E9ED] text-left">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 sm:py-16">
        <div className="grid grid-cols-2 md:grid-cols-5 gap-8 pb-10 border-b border-[#E5E9ED]">
          {/* Brand */}
          <div className="col-span-2 md:col-span-1 space-y-3">
            <Logo />
            <p className="text-xs text-[#697586] leading-relaxed max-w-xs">
              Intelligent recruitment workflows for modern hiring teams and candidates.
            </p>
          </div>

          {/* Product */}
          <div className="space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#14243A]">
              Product
            </h3>
            <ul className="space-y-2 text-sm text-[#526174]">
              <li>
                <Link href="#product" className="hover:text-[#14243A] transition-colors">
                  Resume Intelligence
                </Link>
              </li>
              <li>
                <Link href="#product" className="hover:text-[#14243A] transition-colors">
                  Candidate Matching
                </Link>
              </li>
              <li>
                <Link href="#how-it-works" className="hover:text-[#14243A] transition-colors">
                  How It Works
                </Link>
              </li>
            </ul>
          </div>

          {/* Candidate */}
          <div className="space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#14243A]">
              Candidates
            </h3>
            <ul className="space-y-2 text-sm text-[#526174]">
              <li>
                <Link href="/jobs" className="hover:text-[#14243A] transition-colors">
                  Browse Jobs
                </Link>
              </li>
              <li>
                <Link href="/candidate/applications" className="hover:text-[#14243A] transition-colors">
                  My Applications
                </Link>
              </li>
              <li>
                <Link href="/candidate/resume" className="hover:text-[#14243A] transition-colors">
                  Resume Management
                </Link>
              </li>
            </ul>
          </div>

          {/* Recruiter */}
          <div className="space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#14243A]">
              Recruiters
            </h3>
            <ul className="space-y-2 text-sm text-[#526174]">
              <li>
                <Link href="/recruiter/jobs" className="hover:text-[#14243A] transition-colors">
                  Manage Jobs
                </Link>
              </li>
              <li>
                <Link href="/recruiter/applicants" className="hover:text-[#14243A] transition-colors">
                  Review Applicants
                </Link>
              </li>
              <li>
                <Link href="/recruiter/analytics" className="hover:text-[#14243A] transition-colors">
                  Hiring Analytics
                </Link>
              </li>
            </ul>
          </div>

          {/* Account */}
          <div className="space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#14243A]">
              Account
            </h3>
            <ul className="space-y-2 text-sm text-[#526174]">
              <li>
                <Link href="/login" className="hover:text-[#14243A] transition-colors">
                  Log In
                </Link>
              </li>
              <li>
                <Link href="/register" className="hover:text-[#14243A] transition-colors">
                  Get Started
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="pt-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#697586]">
          <p>© {new Date().getFullYear()} Talent-AI. All rights reserved.</p>
          <p>Enterprise Recruitment &amp; Talent Management Platform</p>
        </div>
      </div>
    </footer>
  );
}
