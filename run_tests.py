"""
运行所有系统测试
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

if __name__ == '__main__':
    import unittest
    
    # 切换到tests目录
    tests_dir = os.path.join(os.path.dirname(__file__), 'tests')
    os.chdir(tests_dir)
    
    # 发现并运行所有测试
    loader = unittest.TestLoader()
    start_dir = os.path.dirname(__file__) if os.path.dirname(__file__) else '.'
    suite = loader.discover(start_dir='tests', pattern='test_*.py')
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2, buffer=True)
    result = runner.run(suite)
    
    # 输出总结
    print("\n" + "="*70)
    print("测试总结".center(70))
    print("="*70)
    print(f"运行测试数: {result.testsRun}")
    print(f"成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    print("="*70)
    
    if result.failures:
        print("\n失败的测试:")
        for test, traceback in result.failures:
            print(f"  - {test}")
            print(f"    错误: {traceback.split(chr(10))[-2] if traceback else 'N/A'}")
    
    if result.errors:
        print("\n错误的测试:")
        for test, traceback in result.errors:
            print(f"  - {test}")
            print(f"    错误: {traceback.split(chr(10))[-2] if traceback else 'N/A'}")
    
    # 返回是否全部通过
    success = len(result.failures) == 0 and len(result.errors) == 0
    
    if success:
        print("\n所有测试通过！")
    else:
        print("\n部分测试失败，请检查上述错误信息。")
    
    sys.exit(0 if success else 1)










