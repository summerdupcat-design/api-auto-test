import pytest,os

if __name__ == '__main__':
    # 运行所有测试用例
    pytest.main()
    os.system('allure generate -c -o report ./temps/allure-results')