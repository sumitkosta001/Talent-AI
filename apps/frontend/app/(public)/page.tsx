import React from 'react';
import Navbar from '@/components/landing/Navbar';
import Hero from '@/components/landing/Hero';
import ValueProps from '@/components/landing/ValueProps';
import Features from '@/components/landing/Features';
import HowItWorks from '@/components/landing/HowItWorks';
import SolutionsSection from '@/components/landing/SolutionsSection';
import FooterCTA from '@/components/landing/FooterCTA';
import Footer from '@/components/landing/Footer';

export default function Page() {
  return (
    <div className="min-h-screen bg-[#F8F9F7] text-[#202A35] font-sans antialiased">
      <Navbar />
      <main>
        <Hero />
        <ValueProps />
        <Features />
        <HowItWorks />
        <SolutionsSection />
        <FooterCTA />
      </main>
      <Footer />
    </div>
  );
}
