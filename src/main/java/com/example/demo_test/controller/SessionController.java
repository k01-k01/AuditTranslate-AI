package com.example.demo_test.controller;

import com.example.demo_test.dto.Result;
import com.example.demo_test.service.SessionService;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/session")
public class SessionController {

    @Autowired
    private SessionService sessionService;

    /**
     * 获取当前用户的所有会话列表
     */
    @GetMapping("/list")
    public Result<?> getSessionList(@RequestAttribute("userId") Long userId) {
        List<Map<String, String>> sessions = sessionService.getUserSessions(userId);
        return Result.success(sessions);
    }

    /**
     * 使所有设备退出登录（除了当前设备）
     */
    @PostMapping("/logout-all")
    public Result<?> logoutAllDevices(
            @RequestAttribute("userId") Long userId,
            HttpServletRequest request) {
        String token = request.getHeader("Authorization");
        if (token != null && token.startsWith("Bearer ")) {
            token = token.substring(7);
        }
        
        int count = sessionService.invalidateAllSessions(userId, token);
        return Result.success("已使 " + count + " 个设备退出登录");
    }

    /**
     * 使指定会话失效
     */
    @PostMapping("/logout/{sessionId}")
    public Result<?> logoutSession(
            @PathVariable String sessionId,
            @RequestAttribute("userId") Long userId) {
        boolean success = sessionService.invalidateSession(userId, sessionId);
        if (success) {
            return Result.success("会话已失效");
        } else {
            return Result.error("会话不存在");
        }
    }
}
