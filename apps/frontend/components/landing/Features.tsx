import React from 'react';
import { Check, FileText, TrendingUp, Users } from 'lucide-react';

export default function Features() {
  return (
    <section id="product" className="bg-[#F8F9F7] border-b border-[#E5E9ED] py-20 sm:py-24">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-20 sm:space-y-24">
        {/* Section Header */}
        <div className="max-w-2xl text-left space-y-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#168C83]">
            Platform Capabilities
          </p>
          <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight text-[#14243A]">
            Structured tools for every stage of hiring
          </h2>
          <p className="text-base text-[#526174] leading-relaxed">
            Built around real recruitment workflows—from document parsing and skill alignment to pipeline management and hiring analytics.
          </p>
        </div>

        {/* Feature A: Resume Intelligence */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          <div className="lg:col-span-5 space-y-4 text-left">
            <h3 className="text-xl sm:text-2xl font-semibold text-[#14243A]">
              Resume Intelligence
            </h3>
            <p className="text-sm sm:text-base text-[#526174] leading-relaxed">
              Automatically process uploaded PDF and DOCX resumes into structured candidate profiles so teams can review qualifications without manual data entry.
            </p>
            <ul className="space-y-2.5 pt-1 text-sm text-[#202A35]">
              {[
                'Resume upload with PDF and DOCX document processing',
                'Automated skills and work experience extraction',
                'Structured, searchable candidate profiles',
              ].map((point) => (
                <li key={point} className="flex items-start gap-2.5">
                  <Check className="w-4 h-4 text-[#168C83] mt-0.5 flex-shrink-0" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="lg:col-span-7">
            <div className="bg-white border border-[#E5E9ED] rounded-lg shadow-sm p-5 space-y-4 text-left">
              <div className="flex items-center justify-between border-b border-[#E5E9ED] pb-3">
                <div className="flex items-center gap-2.5">
                  <div className="w-8 h-8 rounded bg-[#F8F9F7] border border-[#E5E9ED] flex items-center justify-center text-[#14243A]">
                    <FileText className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-sm font-medium text-[#14243A]">
                      elena_rostova_resume.pdf
                    </div>
                    <div className="text-xs text-[#697586]">Parsed · 248 KB</div>
                  </div>
                </div>
                <span className="text-[11px] font-medium text-[#168C83] bg-[#168C83]/10 px-2.5 py-1 rounded">
                  Extraction Complete
                </span>
              </div>

              <div className="space-y-3">
                <div>
                  <div className="text-[11px] font-medium uppercase tracking-wider text-[#697586] mb-1.5">
                    Extracted Skills
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {['Python', 'FastAPI', 'PostgreSQL', 'Docker', 'Redis', 'System Design'].map(
                      (skill) => (
                        <span
                          key={skill}
                          className="text-xs text-[#202A35] bg-[#F8F9F7] border border-[#E5E9ED] px-2.5 py-1 rounded"
                        >
                          {skill}
                        </span>
                      )
                    )}
                  </div>
                </div>

                <div className="pt-2 border-t border-[#E5E9ED] grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <div className="text-[11px] font-medium uppercase tracking-wider text-[#697586]">
                      Experience
                    </div>
                    <div className="text-sm font-medium text-[#14243A] mt-0.5">
                      6+ Years Backend Engineering
                    </div>
                  </div>
                  <div>
                    <div className="text-[11px] font-medium uppercase tracking-wider text-[#697586]">
                      Education
                    </div>
                    <div className="text-sm font-medium text-[#14243A] mt-0.5">
                      B.S. Computer Science
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Feature B: AI-Powered Matching (Alternating) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          <div className="lg:col-span-7 order-2 lg:order-1">
            <div className="bg-white border border-[#E5E9ED] rounded-lg shadow-sm p-5 space-y-4 text-left">
              <div className="flex items-center justify-between border-b border-[#E5E9ED] pb-3">
                <div>
                  <div className="text-sm font-medium text-[#14243A]">
                    Candidate-Job Alignment
                  </div>
                  <div className="text-xs text-[#697586]">
                    Role: Senior Backend Engineer
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-lg font-semibold text-[#168C83]">94%</div>
                  <div className="text-[11px] text-[#697586]">Overall Match</div>
                </div>
              </div>

              <div className="space-y-3">
                {[
                  { label: 'Core Technical Skills', score: 96 },
                  { label: 'Role & Domain Experience', score: 92 },
                  { label: 'Architecture & Tooling', score: 88 },
                ].map((metric) => (
                  <div key={metric.label} className="space-y-1.5">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-[#202A35] font-medium">{metric.label}</span>
                      <span className="text-[#526174] font-medium">{metric.score}%</span>
                    </div>
                    <div className="h-1.5 w-full bg-[#F8F9F7] rounded overflow-hidden border border-[#E5E9ED]">
                      <div
                        className="h-full bg-[#168C83] rounded"
                        style={{ width: `${metric.score}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="lg:col-span-5 order-1 lg:order-2 space-y-4 text-left">
            <h3 className="text-xl sm:text-2xl font-semibold text-[#14243A]">
              AI-Powered Matching
            </h3>
            <p className="text-sm sm:text-base text-[#526174] leading-relaxed">
              Evaluate candidate-job similarity by comparing extracted skills and experience against specific role requirements, surfacing clear match scores.
            </p>
            <ul className="space-y-2.5 pt-1 text-sm text-[#202A35]">
              {[
                'Job requirement analysis and skill alignment',
                'Semantic candidate-job similarity scoring',
                'Transparent match score presentation for reviewers',
              ].map((point) => (
                <li key={point} className="flex items-start gap-2.5">
                  <Check className="w-4 h-4 text-[#168C83] mt-0.5 flex-shrink-0" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Feature C: Recruitment Management */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          <div className="lg:col-span-5 space-y-4 text-left">
            <h3 className="text-xl sm:text-2xl font-semibold text-[#14243A]">
              Recruitment Management
            </h3>
            <p className="text-sm sm:text-base text-[#526174] leading-relaxed">
              Coordinate job postings, applicant reviews, status transitions, and offer responses in a unified pipeline shared between recruiters and candidates.
            </p>
            <ul className="space-y-2.5 pt-1 text-sm text-[#202A35]">
              {[
                'Centralized job posting and applicant management',
                'Audited application status tracking and history',
                'Built-in candidate offer acceptance workflows',
              ].map((point) => (
                <li key={point} className="flex items-start gap-2.5">
                  <Check className="w-4 h-4 text-[#168C83] mt-0.5 flex-shrink-0" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="lg:col-span-7">
            <div className="bg-white border border-[#E5E9ED] rounded-lg shadow-sm p-5 space-y-3 text-left">
              <div className="flex items-center justify-between border-b border-[#E5E9ED] pb-3">
                <div className="flex items-center gap-2 text-sm font-medium text-[#14243A]">
                  <Users className="w-4 h-4 text-[#526174]" />
                  <span>Application Pipeline</span>
                </div>
                <span className="text-xs text-[#697586]">Updated in real time</span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-1">
                {[
                  { stage: 'Applied', count: 24, note: 'New submissions' },
                  { stage: 'Screening', count: 14, note: 'Under review' },
                  { stage: 'Interview', count: 6, note: 'Scheduled' },
                  { stage: 'Offer', count: 2, note: 'Pending response' },
                ].map((col) => (
                  <div
                    key={col.stage}
                    className="p-3 rounded border border-[#E5E9ED] bg-[#F8F9F7]"
                  >
                    <div className="text-xs font-medium text-[#526174]">{col.stage}</div>
                    <div className="text-lg font-semibold text-[#14243A] mt-1">
                      {col.count}
                    </div>
                    <div className="text-[11px] text-[#697586] mt-0.5">{col.note}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Feature D: Analytics and Insights (Alternating) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          <div className="lg:col-span-7 order-2 lg:order-1">
            <div className="bg-white border border-[#E5E9ED] rounded-lg shadow-sm p-5 space-y-4 text-left">
              <div className="flex items-center justify-between border-b border-[#E5E9ED] pb-3">
                <div className="flex items-center gap-2 text-sm font-medium text-[#14243A]">
                  <TrendingUp className="w-4 h-4 text-[#168C83]" />
                  <span>Recruitment Overview</span>
                </div>
                <span className="text-xs text-[#697586]">Last 30 days</span>
              </div>
              <div className="grid grid-cols-3 gap-3">
                {[
                  { label: 'Active Jobs', value: '12' },
                  { label: 'Resumes Screened', value: '184' },
                  { label: 'Avg. Match Score', value: '82%' },
                ].map((stat) => (
                  <div
                    key={stat.label}
                    className="p-3 rounded border border-[#E5E9ED] bg-[#F8F9F7]"
                  >
                    <div className="text-[11px] text-[#697586]">{stat.label}</div>
                    <div className="text-lg font-semibold text-[#14243A] mt-0.5">
                      {stat.value}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="lg:col-span-5 order-1 lg:order-2 space-y-4 text-left">
            <h3 className="text-xl sm:text-2xl font-semibold text-[#14243A]">
              Analytics and Insights
            </h3>
            <p className="text-sm sm:text-base text-[#526174] leading-relaxed">
              Monitor screening progress, application volume, and candidate match distributions with clear performance indicators.
            </p>
            <ul className="space-y-2.5 pt-1 text-sm text-[#202A35]">
              {[
                'Recruitment statistics across open roles',
                'Candidate application and screening progress',
                'Clear performance indicators for hiring teams',
              ].map((point) => (
                <li key={point} className="flex items-start gap-2.5">
                  <Check className="w-4 h-4 text-[#168C83] mt-0.5 flex-shrink-0" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
