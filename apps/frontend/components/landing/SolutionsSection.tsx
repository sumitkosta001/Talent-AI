import React from 'react';
import Link from 'next/link';
import { ArrowRight, Briefcase, CheckCircle2, FileText, UserCheck } from 'lucide-react';

export default function SolutionsSection() {
  return (
    <section id="solutions" className="bg-[#F8F9F7] border-b border-[#E5E9ED] py-20 sm:py-24">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-20">
        {/* Candidate Experience */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          <div className="lg:col-span-5 space-y-5 text-left">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#168C83]">
              For Candidates
            </p>
            <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight text-[#14243A]">
              Manage your career search with clarity
            </h2>
            <p className="text-sm sm:text-base text-[#526174] leading-relaxed">
              Present your experience clearly, discover roles that match your background, and track every application stage in real time.
            </p>
            <ul className="space-y-2.5 text-sm text-[#202A35]">
              {[
                'Build a professional profile',
                'Upload and manage resumes',
                'Discover relevant opportunities',
                'Track applications and offer responses',
              ].map((item) => (
                <li key={item} className="flex items-center gap-2.5">
                  <CheckCircle2 className="w-4 h-4 text-[#168C83] flex-shrink-0" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
            <div className="pt-2">
              <Link
                href="/register"
                className="inline-flex items-center gap-1.5 text-sm font-medium text-[#14243A] hover:text-[#168C83] transition-colors"
              >
                Create candidate account
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>

          {/* Candidate UI Preview */}
          <div className="lg:col-span-7">
            <div className="bg-white border border-[#E5E9ED] rounded-lg shadow-sm overflow-hidden text-left">
              <div className="px-4 py-3 border-b border-[#E5E9ED] bg-[#F8F9F7] flex items-center justify-between">
                <span className="text-xs font-semibold text-[#14243A]">
                  My Applications
                </span>
                <span className="text-[11px] text-[#697586]">2 Active</span>
              </div>
              <div className="divide-y divide-[#E5E9ED]">
                <div className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div className="w-9 h-9 rounded-md bg-[#F8F9F7] border border-[#E5E9ED] flex items-center justify-center text-[#14243A]">
                      <Briefcase className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="text-sm font-medium text-[#14243A]">
                        Senior Backend Engineer
                      </div>
                      <div className="text-xs text-[#697586] mt-0.5">
                        Applied Oct 18 · Resume: elena_rostova_resume.pdf
                      </div>
                    </div>
                  </div>
                  <span className="text-[11px] font-medium text-[#168C83] bg-[#168C83]/10 border border-[#168C83]/20 px-2.5 py-1 rounded w-fit">
                    Offer Received
                  </span>
                </div>

                <div className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div className="w-9 h-9 rounded-md bg-[#F8F9F7] border border-[#E5E9ED] flex items-center justify-center text-[#14243A]">
                      <FileText className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="text-sm font-medium text-[#14243A]">
                        Platform Infrastructure Engineer
                      </div>
                      <div className="text-xs text-[#697586] mt-0.5">
                        Applied Oct 22 · 88% Skill Match
                      </div>
                    </div>
                  </div>
                  <span className="text-[11px] font-medium text-[#526174] bg-[#F8F9F7] border border-[#E5E9ED] px-2.5 py-1 rounded w-fit">
                    Shortlisted
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Divider */}
        <div className="border-t border-[#E5E9ED]" />

        {/* Recruiter Experience */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          {/* Recruiter UI Preview */}
          <div className="lg:col-span-7 order-2 lg:order-1">
            <div className="bg-white border border-[#E5E9ED] rounded-lg shadow-sm overflow-hidden text-left">
              <div className="px-4 py-3 border-b border-[#E5E9ED] bg-[#F8F9F7] flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <UserCheck className="w-4 h-4 text-[#14243A]" />
                  <span className="text-xs font-semibold text-[#14243A]">
                    Applicant Review · Senior Backend Engineer
                  </span>
                </div>
                <span className="text-[11px] font-medium text-[#168C83]">
                  94% Match
                </span>
              </div>
              <div className="p-4 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <div className="text-sm font-semibold text-[#14243A]">
                      Elena Rostova
                    </div>
                    <div className="text-xs text-[#697586]">
                      elena.rostova@example.com · 6 yrs experience
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-medium text-[#202A35] border border-[#E5E9ED] bg-[#F8F9F7] px-2.5 py-1 rounded">
                      Preview Resume
                    </span>
                    <span className="text-xs font-medium text-white bg-[#14243A] px-2.5 py-1 rounded">
                      Update Status
                    </span>
                  </div>
                </div>
                <div className="pt-3 border-t border-[#E5E9ED] text-xs text-[#526174] space-y-1.5">
                  <div className="font-medium text-[#202A35]">Audit History</div>
                  <div className="flex items-center justify-between text-[11px] text-[#697586]">
                    <span>Applied → Screening → Shortlisted</span>
                    <span>Updated 2h ago</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="lg:col-span-5 order-1 lg:order-2 space-y-5 text-left">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#168C83]">
              For Recruiters
            </p>
            <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight text-[#14243A]">
              Evaluate applicants faster and hire with structure
            </h2>
            <p className="text-sm sm:text-base text-[#526174] leading-relaxed">
              Publish roles, review parsed candidate profiles side-by-side with match scores, and manage your hiring pipeline without spreadsheets.
            </p>
            <ul className="space-y-2.5 text-sm text-[#202A35]">
              {[
                'Create and manage job postings',
                'Review structured candidate profiles',
                'Screen and shortlist candidates',
                'Manage hiring pipelines with audit history',
              ].map((item) => (
                <li key={item} className="flex items-center gap-2.5">
                  <CheckCircle2 className="w-4 h-4 text-[#168C83] flex-shrink-0" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
            <div className="pt-2">
              <Link
                href="/register"
                className="inline-flex items-center gap-1.5 text-sm font-medium text-[#14243A] hover:text-[#168C83] transition-colors"
              >
                Start hiring with Talent-AI
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
