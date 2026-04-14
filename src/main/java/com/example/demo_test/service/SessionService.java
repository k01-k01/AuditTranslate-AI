package com.example.demo_test.service;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;

import java.util.*;
import java.util.concurrent.TimeUnit;

@Service
public class SessionService {

    private static final String SESSION_KEY_PREFIX = "user:sessions:";
    private static final String TOKEN_SESSION_PREFIX = "token:session:";
    private static final long SESSION_EXPIRATION = 7 * 24 * 60 * 60 * 1000L; // 7天

    @Autowired
    private RedisTemplate<String, Object> redisTemplate;

    /**
     * 创建新会话
     */
    public String createSession(Long userId, String token, String device, String ip) {
        String sessionId = UUID.randomUUID().toString();
        
        // 存储会话信息
        String sessionKey = SESSION_KEY_PREFIX + userId;
        Map<String, String> sessionInfo = new HashMap<>();
        sessionInfo.put("sessionId", sessionId);
        sessionInfo.put("token", token);
        sessionInfo.put("device", device);
        sessionInfo.put("ip", ip);
        sessionInfo.put("loginTime", new Date().toString());
        sessionInfo.put("active", "true");
        
        // 存储到Hash
        redisTemplate.opsForHash().put(sessionKey, sessionId, sessionInfo);
        redisTemplate.expire(sessionKey, 7, TimeUnit.DAYS);
        
        // 存储Token到Session的映射
        String tokenSessionKey = TOKEN_SESSION_PREFIX + token;
        redisTemplate.opsForValue().set(tokenSessionKey, sessionId, 7, TimeUnit.DAYS);
        
        return sessionId;
    }

    /**
     * 获取用户的所有会话
     */
    public List<Map<String, String>> getUserSessions(Long userId) {
        String sessionKey = SESSION_KEY_PREFIX + userId;
        Map<Object, Object> sessions = redisTemplate.opsForHash().entries(sessionKey);
        
        List<Map<String, String>> sessionList = new ArrayList<>();
        for (Object value : sessions.values()) {
            if (value instanceof Map) {
                @SuppressWarnings("unchecked")
                Map<String, String> session = (Map<String, String>) value;
                sessionList.add(session);
            }
        }
        
        // 按登录时间排序，最新的在前
        sessionList.sort((a, b) -> b.getOrDefault("loginTime", "").compareTo(a.getOrDefault("loginTime", "")));
        
        return sessionList;
    }

    /**
     * 根据Token获取会话信息
     */
    public Map<String, String> getSessionByToken(String token) {
        String tokenSessionKey = TOKEN_SESSION_PREFIX + token;
        String sessionId = (String) redisTemplate.opsForValue().get(tokenSessionKey);
        
        if (sessionId == null) {
            return null;
        }
        
        // 需要遍历所有用户的会话来找到这个session
        // 这里简化处理，实际可以通过双射来优化
        return null;
    }

    /**
     * 使指定会话失效
     */
    public boolean invalidateSession(Long userId, String sessionId) {
        String sessionKey = SESSION_KEY_PREFIX + userId;
        
        // 获取会话信息
        Object sessionObj = redisTemplate.opsForHash().get(sessionKey, sessionId);
        if (sessionObj == null) {
            return false;
        }
        
        @SuppressWarnings("unchecked")
        Map<String, String> session = (Map<String, String>) sessionObj;
        String token = session.get("token");
        
        // 删除Token到Session的映射
        if (token != null) {
            String tokenSessionKey = TOKEN_SESSION_PREFIX + token;
            redisTemplate.delete(tokenSessionKey);
        }
        
        // 删除会话
        redisTemplate.opsForHash().delete(sessionKey, sessionId);
        
        return true;
    }

    /**
     * 使所有会话失效（除了当前会话）
     */
    public int invalidateAllSessions(Long userId, String currentToken) {
        String sessionKey = SESSION_KEY_PREFIX + userId;
        Map<Object, Object> sessions = redisTemplate.opsForHash().entries(sessionKey);
        
        int count = 0;
        for (Map.Entry<Object, Object> entry : sessions.entrySet()) {
            @SuppressWarnings("unchecked")
            Map<String, String> session = (Map<String, String>) entry.getValue();
            String token = session.get("token");
            
            // 跳过当前Token
            if (token != null && token.equals(currentToken)) {
                continue;
            }
            
            // 删除Token到Session的映射（将其加入黑名单）
            if (token != null) {
                String tokenSessionKey = TOKEN_SESSION_PREFIX + token;
                redisTemplate.delete(tokenSessionKey);
            }
            
            // 删除会话
            redisTemplate.opsForHash().delete(sessionKey, entry.getKey());
            count++;
        }
        
        return count;
    }

    /**
     * 检查Token是否属于指定用户
     */
    public boolean isTokenBelongsToUser(Long userId, String token) {
        List<Map<String, String>> sessions = getUserSessions(userId);
        for (Map<String, String> session : sessions) {
            if (token.equals(session.get("token"))) {
                return true;
            }
        }
        return false;
    }
}
