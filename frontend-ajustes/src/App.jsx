import { Routes, Route } from 'react-router-dom';
import PublicLayout from '@/shared/layouts/PublicLayout';
import AccountLayout from '@/shared/layouts/AccountLayout';
import ProtectedRoute from '@/shared/auth/ProtectedRoute';

// Área pública
import HomePage from '@/areas/public/home/HomePage';
import AboutPage from '@/areas/public/about/AboutPage';
import ServicesPage from '@/areas/public/services/ServicesPage';
import ProductsPage from '@/areas/public/products/ProductsPage';
import ProductDetailPage from '@/areas/public/products/ProductDetailPage/ProductDetailPage';
import ContactPage from '@/areas/public/contact/ContactPage';
import LoginPage from '@/areas/public/login/LoginPage';
import NotFoundPage from '@/areas/public/errors/NotFoundPage';
import FeatureUnavailablePage from '@/areas/public/errors/FeatureUnavailablePage';

import CrashTest from '@/shared/errors/CrashTest';

// Área privada
import ClientAreaPage from '@/areas/private/client-area/ClientAreaPage';
import AdminProductsPage from '@/areas/private/admin/products/AdminProductsPage';

/**
 * Mapa de rotas, por área e com o código de erro de cada caso:
 *
 *  PÚBLICAS (PublicLayout)
 *    /  /sobre  /servicos  /produtos  /produtos/:id  /contato
 *    *                         → 404 (rota inexistente)
 *    /__teste-erro-500         → 500 de teste (apenas em desenvolvimento)
 *
 *  CONTA (AccountLayout)
 *    /login                    → pública
 *    /busca /carrinho /cadastro /recuperar-senha
 *                              → 501 (links que existem na interface, mas a função ainda não foi construída)
 *    /conta                    → privada: 401 sem login
 *    /admin                    → privada: 401 sem login · 403 sem papel "admin" (painel de produtos)
 */
export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<HomePage />} />
        <Route path="sobre" element={<AboutPage />} />
        <Route path="servicos" element={<ServicesPage />} />
        <Route path="produtos" element={<ProductsPage />} />
        <Route path="produtos/:id" element={<ProductDetailPage />} />
        <Route path="contato" element={<ContactPage />} />
        {/* Só em desenvolvimento: testa a página 500 (ErrorBoundary) */}
        {import.meta.env.DEV && <Route path="__teste-erro-500" element={<CrashTest />} />}
        <Route path="*" element={<NotFoundPage />} />
      </Route>

      <Route element={<AccountLayout />}>
        <Route path="login" element={<LoginPage />} />

        {/* Recursos ainda não construídos: 501 em vez de página em branco */}
        <Route path="busca" element={<FeatureUnavailablePage feature="Busca no site" />} />
        <Route path="carrinho" element={<FeatureUnavailablePage feature="Carrinho de compras" />} />
        <Route path="cadastro" element={<FeatureUnavailablePage feature="Cadastro de conta" />} />
        <Route path="recuperar-senha" element={<FeatureUnavailablePage feature="Recuperação de senha" />} />

        {/* Área privada */}
        <Route element={<ProtectedRoute />}>
          <Route path="conta" element={<ClientAreaPage />} />
        </Route>
        <Route element={<ProtectedRoute roles={['admin']} />}>
          <Route path="admin" element={<AdminProductsPage />} />
        </Route>
      </Route>
    </Routes>
  );
}
