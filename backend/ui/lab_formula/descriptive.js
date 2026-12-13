    def('first', '첫값', C1, '처음 값', ['s:자료'], 'num', S((a) => a[0]));
    def('last', '끝값', C1, '마지막 값', ['s:자료'], 'num', S((a) => a[a.length - 1]));

