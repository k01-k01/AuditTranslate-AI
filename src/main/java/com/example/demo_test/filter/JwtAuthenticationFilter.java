package com.example.demo_test.filter;

import com.example.demo_test.service.RedisService;
import com.example.demo_test.util.JwtUtil;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;

@Component
public class JwtAuthenticationFilter extends OncePerRequestFilter {

    @Autowired
    private JwtUtil jwtUtil;

    @Autowired
    private RedisService redisService;

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Override
    protected void doFilterInternal(HttpServletRequest request, 
                                    HttpServletResponse response, 
                                    FilterChain filterChain) throws ServletException, IOException {
        
        // 获取请求路径
        String requestURI = request.getRequestURI();
        
        // 放行认证相关接口
        if (requestURI.contains("/api/auth/login") || 
            requestURI.contains("/api/auth/register") ||
            requestURI.contains("/api/auth/logout")) {
            filterChain.doFilter(request, response);
            return;
        }

        // 获取Token
        String token = request.getHeader(jwtUtil.getHeader());
        
        if (token == null) {
            sendUnauthorizedResponse(response, "未提供Token");
            return;
        }

        // 移除Bearer前缀
        if (token.startsWith(jwtUtil.getPrefix() + " ")) {
            token = token.substring(jwtUtil.getPrefix().length() + 1);
        }

        // 验证Token
        if (!jwtUtil.validateToken(token)) {
            sendUnauthorizedResponse(response, "Token无效");
            return;
        }

        // 检查Token是否在黑名单中
        if (redisService.isTokenBlacklisted(token)) {
            sendUnauthorizedResponse(response, "Token已失效，请重新登录");
            return;
        }

        // 获取用户信息
        Long userId = jwtUtil.getUserIdFromToken(token);
        String username = jwtUtil.getUsernameFromToken(token);

        // 将用户信息存入请求属性
        request.setAttribute("userId", userId);
        request.setAttribute("username", username);

        // 设置SecurityContext
        UsernamePasswordAuthenticationToken authentication = 
            new UsernamePasswordAuthenticationToken(userId, null, new ArrayList<>());
        SecurityContextHolder.getContext().setAuthentication(authentication);

        // 继续过滤链
        filterChain.doFilter(request, response);
    }

    private void sendUnauthorizedResponse(HttpServletResponse response, String message) throws IOException {
        response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        
        Map<String, Object> errorResponse = new HashMap<>();
        errorResponse.put("code", 401);
        errorResponse.put("message", message);
        errorResponse.put("data", null);
        
        objectMapper.writeValue(response.getOutputStream(), errorResponse);
    }
}
