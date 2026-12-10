import React from 'react';
import { FileSearch, GitCompare, Kanban, BarChart3 } from 'lucide-react';

const VALUE_PROPS = [
  {
    icon: FileSearch,
    title: 'Smarter Resume Screening',
    description:
      'Extract relevant candidate information and organize resumes for efficient evaluation.',
  },
  {
    icon: GitCompare,
    title: 'Intelligent Candidate Matching',
    description:
      'Identify candidates whose skills and experience align with job requirements.',
  },
  {
    icon: Kanban,
    title: 'Streamlined Recruitment',
    description:
      'Manage applications, candidate progress, and recruitment workflows in one place.',
  },
  {
    icon: BarChart3,
    title: 'Better Hiring Insights',
    description:
      'Make recruitment decisions with structured candidate information and useful analytics.',
  },
];

export default function ValueProps() {
  return (
    <section className="bg-white border-b border-[#E5E9ED]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 sm:py-16">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
          {VALUE_PROPS.map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="text-left space-y-2.5">
                <div className="w-9 h-9 rounded-md border border-[#E5E9ED] bg-[#F8F9F7] flex items-center justify-center text-[#14243A]">
                  <Icon className="w-4 h-4 stroke-[1.75]" />
                </div>
                <h2 className="text-sm font-semibold text-[#14243A]">
                  {item.title}
                </h2>
                <p className="text-sm text-[#697586] leading-relaxed">
                  {item.description}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
