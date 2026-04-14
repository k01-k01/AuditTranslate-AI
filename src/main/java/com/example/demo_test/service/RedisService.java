package com.example.demo_test.service;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;

import java.util.concurrent.TimeUnit;

@Service
public class RedisService {

    @Autowired
    private RedisTemplate<String, Object> redisTemplate;

    // ==================== Token 黑名单管理 ====================

    /**
     * 将Token加入黑名单
     * @param token JWT token
     * @param remainingTime 剩余有效时间（毫秒）
     */
    public void addTokenToBlacklist(String token, long remainingTime) {
        if (remainingTime > 0) {
            String key = "jwt:blacklist:" + token;
            redisTemplate.opsForValue().set(key, "1", remainingTime, TimeUnit.MILLISECONDS);
        }
    }

    /**
     * 检查Token是否在黑名单中
     * @param token JWT token
     * @return true表示在黑名单中
     */
    public boolean isTokenBlacklisted(String token) {
        String key = "jwt:blacklist:" + token;
        return Boolean.TRUE.equals(redisTemplate.hasKey(key));
    }

    // ==================== 用户会话管理 ====================

    /**
     * 存储用户会话信息
     * @param userId 用户ID
     * @param username 用户名
     * @param token JWT token
     */
    public void setUserSession(Long userId, String username, String token) {
        String key = "user:session:" + userId;
        redisTemplate.opsForValue().set(key, token, 7, TimeUnit.DAYS);
    }

    /**
     * 获取用户会话
     * @param userId 用户ID
     * @return token
     */
    public String getUserSession(Long userId) {
        String key = "user:session:" + userId;
        return (String) redisTemplate.opsForValue().get(key);
    }

    /**
     * 删除用户会话
     * @param userId 用户ID
     */
    public void deleteUserSession(Long userId) {
        String key = "user:session:" + userId;
        redisTemplate.delete(key);
    }

    // ==================== 通用操作 ====================

    /**
     * 设置缓存
     */
    public void set(String key, Object value, long timeout, TimeUnit unit) {
        redisTemplate.opsForValue().set(key, value, timeout, unit);
    }

    /**
     * 获取缓存
     */
    public Object get(String key) {
        return redisTemplate.opsForValue().get(key);
    }

    /**
     * 删除缓存
     */
    public void delete(String key) {
        redisTemplate.delete(key);
    }

    /**
     * 检查key是否存在
     */
    public boolean exists(String key) {
        return Boolean.TRUE.equals(redisTemplate.hasKey(key));
    }
}
