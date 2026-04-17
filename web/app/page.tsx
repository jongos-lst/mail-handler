import { Nav } from "@/components/nav";
import { Hero } from "@/components/hero";
import { CategoriesGrid } from "@/components/categories-grid";
import { HowItWorks } from "@/components/how-it-works";
import { Faq } from "@/components/faq";
import { Footer } from "@/components/footer";

export default function LandingPage() {
  return (
    <>
      <Nav />
      <main className="flex-1">
        <Hero />
        <CategoriesGrid />
        <HowItWorks />
        <Faq />
      </main>
      <Footer />
    </>
  );
}
