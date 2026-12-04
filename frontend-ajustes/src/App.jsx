import { Routes, Route, Navigate } from 'react-router-dom';
import PublicLayout from '@/shared/layouts/PublicLayout';
import AccountLayout from '@/shared/layouts/AccountLayout';
import ProtectedRoute from '@/shared/auth/ProtectedRoute';

// Área pública
import HomePage from '@/areas/public/home/HomePage';
import AboutPage from '@/areas/public/about/AboutPage';
import ServicesPage from '@/areas/public/services/ServicesPage';
import ProductsPage from '@/areas/public/products/ProductsPage';
import ProductDetailPage from '@/areas/public/products/ProductDetailPage/ProductDetailPage';
import ServiceDetailPage from '@/areas/public/services/ServiceDetailPage/ServiceDetailPage';
import ContactPage from '@/areas/public/contact/ContactPage';
import LoginPage from '@/areas/public/login/LoginPage';
import ForgotPasswordPage from '@/areas/public/login/ForgotPasswordPage';
import ResetPasswordPage from '@/areas/public/login/ResetPasswordPage';
import NotFoundPage from '@/areas/public/errors/NotFoundPage';
import FeatureUnavailablePage from '@/areas/public/errors/FeatureUnavailablePage';

import CrashTest from '@/shared/errors/CrashTest';

// Área privada
import ClientAreaPage from '@/areas/private/client-area/ClientAreaPage';
import AdminLayout from '@/areas/private/admin/AdminLayout/AdminLayout';
import AdminProductsPage from '@/areas/private/admin/products/AdminProductsPage';
import AdminServicesPage from '@/areas/private/admin/services/AdminServicesPage';
import AdminNewsPage from '@/areas/private/admin/news/AdminNewsPage';
import AccountSettingsPage from '@/areas/private/account/AccountSettingsPage';
import ClientAreaLayout from '@/areas/private/client-area/ClientAreaLayout/ClientAreaLayout';
import ClientNewsPage from '@/areas/private/client-area/news/ClientNewsPage';

/**
 * Mapa de rotas, por área e com o código de erro de cada caso:
 *
 *  PÚBLICAS (PublicLayout)
 *    /  /sobre  /servicos  /servicos/:id  /produtos  /produtos/:id  /contato
 *    *                         → 404 (rota inexistente)
 *    /__teste-erro-500         → 500 de teste (apenas em desenvolvimento)
 *
 *  CONTA (AccountLayout)
 *    /login                    → pública
 *    /busca /carrinho /cadastro → 501 (links ainda sem função)
 *    /recuperar-senha           → solicitar link por e-mail
 *    /redefinir-senha           → escolher nova senha com token
 *    /conta  /conta/novidades  /conta/dados → privadas: 401 sem login
 *    /admin                    → privada (admin): vai para /admin/produtos
 *    /admin/produtos           → privada: 401 sem login · 403 sem papel "admin"
 *    /admin/servicos           → privada: 401 sem login · 403 sem papel "admin"
 *    /admin/novidades          → privada: 401 sem login · 403 sem papel "admin"
 *    /admin/conta              → privada (admin): editar a própria conta (mesma tela de /conta/dados)
 */
export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<HomePage />} />
        <Route path="sobre" element={<AboutPage />} />
        <Route path="servicos" element={<ServicesPage />} />
        <Route path="servicos/:id" element={<ServiceDetailPage />} />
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
        <Route path="recuperar-senha" element={<ForgotPasswordPage />} />
        <Route path="redefinir-senha" element={<ResetPasswordPage />} />

        {/* Área privada */}
        <Route element={<ProtectedRoute />}>
          {/* Área do cliente: layout com abas. Qualquer usuário logado entra. */}
          <Route path="conta" element={<ClientAreaLayout />}>
            <Route index element={<ClientAreaPage />} />
            <Route path="novidades" element={<ClientNewsPage />} />
            <Route path="dados" element={<AccountSettingsPage />} />
          </Route>
        </Route>
        <Route element={<ProtectedRoute roles={['admin']} />}>
          {/* Painel do administrador: um layout com abas e uma rota por aba */}
          <Route path="admin" element={<AdminLayout />}>
            <Route index element={<Navigate to="produtos" replace />} />
            <Route path="produtos" element={<AdminProductsPage />} />
            <Route path="servicos" element={<AdminServicesPage />} />
            <Route path="novidades" element={<AdminNewsPage />} />
            <Route path="conta" element={<AccountSettingsPage />} />
          </Route>
        </Route>
      </Route>
    </Routes>
  );
}
