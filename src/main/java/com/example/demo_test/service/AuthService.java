package com.example.demo_test.service;

import com.example.demo_test.entity.User;
import com.example.demo_test.mapper.UserMapper;
import com.example.demo_test.util.JwtUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

@Service
public class AuthService {

    @Autowired
    private UserMapper userMapper;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JwtUtil jwtUtil;

    @Autowired
    private RedisService redisService;

    @Autowired
    private SessionService sessionService;

    /**
     * 用户注册
     */
    public User register(String username, String password, String email) {
        // 检查用户名是否存在
        if (userMapper.countByUsername(username) > 0) {
            throw new RuntimeException("用户名已存在");
        }

        // 加密密码
        String encodedPassword = passwordEncoder.encode(password);

        // 创建用户
        User user = new User();
        user.setUsername(username);
        user.setPassword(encodedPassword);
        user.setEmail(email);

        // 插入数据库
        userMapper.insert(user);

        return user;
    }

    /**
     * 用户登录（兼容旧接口）
     */
    public String login(String username, String password) {
        return login(username, password, null, null);
    }

    /**
     * 用户登录，返回JWT Token
     * @param username 用户名
     * @param password 密码
     * @param device 设备信息
     * @param ip IP地址
     * @return JWT Token
     */
    public String login(String username, String password, String device, String ip) {
        // 查询用户
        User user = userMapper.findByUsername(username);
        if (user == null) {
            throw new RuntimeException("用户不存在");
        }

        // 验证密码
        if (!passwordEncoder.matches(password, user.getPassword())) {
            throw new RuntimeException("密码错误");
        }

        // 生成Token
        String token = jwtUtil.generateToken(user.getId(), user.getUsername());

        // 存储用户会话到Redis（兼容旧接口）
        redisService.setUserSession(user.getId(), user.getUsername(), token);

        // 创建新的会话记录（用于多设备管理）
        if (device != null && ip != null) {
            sessionService.createSession(user.getId(), token, device, ip);
        }

        return token;
    }

    /**
     * 用户登出
     */
    public void logout(String token) {
        if (token != null && token.startsWith(jwtUtil.getPrefix() + " ")) {
            token = token.substring(jwtUtil.getPrefix().length() + 1);
        }

        // 验证Token有效性
        if (!jwtUtil.validateToken(token)) {
            throw new RuntimeException("Token无效");
        }

        // 获取Token剩余时间
        long remainingTime = jwtUtil.getRemainingTime(token);

        // 将Token加入黑名单
        redisService.addTokenToBlacklist(token, remainingTime);

        // 删除用户会话
        Long userId = jwtUtil.getUserIdFromToken(token);
        redisService.deleteUserSession(userId);
    }

    /**
     * 根据用户ID获取用户信息
     */
    public User getUserById(Long userId) {
        return userMapper.findById(userId);
    }
}
