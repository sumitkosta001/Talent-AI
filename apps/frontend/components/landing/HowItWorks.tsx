import React from 'react';

const STEPS = [
  {
    number: '01',
    title: 'Create a Profile',
    description:
      'Candidates register and build their professional profiles.',
  },
  {
    number: '02',
    title: 'Upload Your Resume',
    description:
      'The system processes the resume and extracts relevant information.',
  },
  {
    number: '03',
    title: 'Discover Opportunities',
    description:
      'Candidates explore relevant jobs and recruiters identify suitable applicants.',
  },
  {
    number: '04',
    title: 'Manage Applications',
    description:
      'Track applications and recruitment progress through the platform.',
  },
];

export default function HowItWorks() {
  return (
    <section id="how-it-works" className="bg-white border-b border-[#E5E9ED] py-20 sm:py-24">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-2xl text-left space-y-3 mb-14">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#168C83]">
            Workflow
          </p>
          <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight text-[#14243A]">
            How Talent-AI works
          </h2>
          <p className="text-base text-[#526174] leading-relaxed">
            A clear, structured process from initial profile creation to final hiring decisions.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-8 md:gap-6 relative">
          {/* Horizontal connector line on desktop */}
          <div
            aria-hidden="true"
            className="hidden md:block absolute top-4 left-0 right-0 h-px bg-[#E5E9ED]"
          />

          {STEPS.map((step) => (
            <div key={step.number} className="relative text-left space-y-3">
              <div className="inline-flex items-center justify-center w-8 h-8 rounded-md bg-[#F8F9F7] border border-[#E5E9ED] text-xs font-semibold text-[#14243A] relative z-10">
                {step.number}
              </div>
              <h3 className="text-base font-semibold text-[#14243A]">
                {step.title}
              </h3>
              <p className="text-sm text-[#697586] leading-relaxed">
                {step.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
