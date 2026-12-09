from datetime import datetime, timedelta
import pickle

class roomates:
    def __init__(self,p=0):
        if p==0:
            self.name = input("please enter a name: ")
        else:
            self.name =str(p)
        self.startcheck = str(input("Enter start date (DD,MM,YYYY): "))
        self.start = datetime.strptime(self.startcheck, "%d,%m,%Y").date()
        self.finishcheck=str(input("Enter departure date (DD,MM,YYYY): "))
        self.finish =datetime.strptime(self.finishcheck, "%d,%m,%Y").date()
        self.list=[{"name":self.name,"start":self.start,"finish":self.finish}]


    def __str__(self):

        ans="rommats list:"+"\n"
        for i in self.list:
            ans=ans+i["name"]+":  "+str(i["start"].day)+","+str(i["start"].month)+","+str(i["start"].year)+" - "
            ans=ans+str(i["finish"].day)+","+str(i["finish"].month)+","+str(i["finish"].year)+"\n"

        return ans
    @property
    def name(self):
        """return the name"""
        return self._name

    @name.setter
    def name(self,name1):
        """set the name"""
        if(name1==" " or not isinstance(name1,str)):
            raise ValueError("not a name")

        self._name= name1

    @property
    def startcheck(self):
        """return the date"""
        return self._startcheck

    @startcheck.setter
    def startcheck(self, startcheck1):
        i = 0
        # Prompt for start date input
        while i == 0:
            try:
                t = [datetime.strptime(str(startcheck1), "%d,%m,%Y")]

                i = 1  # Exit loop if the date is valid
            except ValueError:
                print("Invalid start date format. Please use DD,MM,YYYY!")
                startcheck1 = str(input("Enter start date (DD,MM,YYYY): "))

        self._startcheck = str(startcheck1)
    @property
    def finishcheck(self):
        """return the date"""
        return self._finishcheck

    @finishcheck.setter
    def finishcheck(self, finishcheck1):
        i = 0
        p = 1
        d = 0
        while i == 0:
            while d == 0:
                try:
                    t = datetime.strptime(str(finishcheck1), "%d,%m,%Y")

                    d = 1
                    p = 0
                except ValueError:
                    print("Invalid depature date format. Please use DD,MM,YYYY.")
                    finishcheck1 = str(input("Enter depatrure date (DD,MM,YYYY): "))
                while p == 0:
                    v = datetime.strptime(str(finishcheck1), "%d,%m,%Y").date()
                    if v < self.start:
                        print("finsh is bigger than start.")
                        finishcheck1 = input("Enter deparure date (DD,MM,YYYY): ")
                        d = 0
                        p = 1
                    else:
                        p = 1
            i = 1
        self._finishcheck = str(finishcheck1)
    def add_roomate(self,p):
        self.list.append({"name":p.name,"start":p.start,"finish":p.finish})
        return self.list
    def remove_roomate(self,p):
        check=0
        for i in self.list:
            if i["name"]==p:
                self.list.pop(check)
            check=check+1
        return self.list

class Bill:
    def __init__(self,listP):
        self.name= input("Enter w-for water or e-for elictric: ")
        self.amountcheck=input("please enter the amount: ")
        self.amount = float(self.amountcheck)
        self.startcheck = str(input("Enter start date (DD,MM,YYYY): "))
        self.start = datetime.strptime(self.startcheck, "%d,%m,%Y").date()
        self.finishcheck=str(input("Enter departure date (DD,MM,YYYY): "))
        self.finish =datetime.strptime(self.finishcheck, "%d,%m,%Y").date()
        self.bill=[]
        self.listP=listP.list
        self.listf=2







    def __str__(self):
        if self.listf == 1:
            ans=""
            return ans
        if self.listf==2:
            ans=""
            return ans
        else:
            if len(self.listf)==1:
                self.listf=self.listf[0]
                check = 0
                ans = ""
                for i in range(len(self.listf[0])):
                    ans = ans + "\n"
                    ans = ans + "Bill type: " + self.listf[0][check]["name"].upper() + ",  "
                    ans = ans + "Date: " + str(self.listf[0][check]["start"].day) + "," + str(
                        self.listf[0][check]["start"].month) + "," + str(self.listf[0][check]["start"].year) + " - "
                    ans = ans + str(self.listf[0][check]["finish"].day) + "," + str(
                        self.listf[0][check]["finish"].month) + "," + str(self.listf[0][check]["finish"].year) + ",  "
                    ans = ans + "Amount need to pay: " + str(self.listf[0][check]["amount"]) + "$,  "
                    ans = ans + "Avrege use per person a day: " + str(self.listf[0][check]["avrege"]) + "$"
                    check = check + 1

                checknum1 = 1
                ans1 = 0
                for i in range(len(self.listf) - 1):
                    ans1 = ans1 + round(self.listf[checknum1]["needs to pay"])
                    ans = ans + "\n" + self.listf[checknum1]["name"] + "- " + str(
                        round(self.listf[checknum1]["needs to pay"])) + "$"
                    ans = ans + " (day amount-" + str(self.listf[checknum1]["day amount"]) + ")"
                    checknum1 = checknum1 + 1
                ans = ans + "\n" + "Sum: " + str(ans1) + "$"

                return ans
            else:
                list1 = [i.copy() for i in self.listf]
                self.listf=list1[0]
                check = 0
                ans = ""
                for i in range(len(self.listf[0])):
                    ans = ans + "\n"
                    ans = ans + "Bill type: " + self.listf[0][check]["name"].upper() + ",  "
                    ans = ans + "Date: " + str(self.listf[0][check]["start"].day) + "," + str(
                        self.listf[0][check]["start"].month) + "," + str(self.listf[0][check]["start"].year) + " - "
                    ans = ans + str(self.listf[0][check]["finish"].day) + "," + str(
                        self.listf[0][check]["finish"].month) + "," + str(self.listf[0][check]["finish"].year) + ",  "
                    ans = ans + "Amount need to pay: " + str(self.listf[0][check]["amount"]) + "$,  "
                    ans = ans + "Avrege use per person a day: " + str(self.listf[0][check]["avrege"]) + "$"
                    check = check + 1

                checknum1 = 1
                ans1 = 0
                for i in range(len(self.listf) - 1):
                    ans1 = ans1 + round(self.listf[checknum1]["needs to pay"])
                    ans = ans + "\n" + self.listf[checknum1]["name"] + "- " + str(
                        round(self.listf[checknum1]["needs to pay"])) + "$"
                    ans = ans + " (day amount-" + str(self.listf[checknum1]["day amount"]) + ")"
                    checknum1 = checknum1 + 1
                ans = ans + "\n" + "Sum: " + str(ans1) + "$"

                self.listf=list1[1]
                ans=ans+"\n"
                check = 0

                for i in range(len(self.listf[0])):
                    ans =ans + "\n"
                    ans = ans + "Bill type: " + self.listf[0][check]["name"].upper() + ",  "
                    ans = ans + "Date: " + str(self.listf[0][check]["start"].day) + "," + str(
                        self.listf[0][check]["start"].month) + "," + str(self.listf[0][check]["start"].year) + " - "
                    ans = ans + str(self.listf[0][check]["finish"].day) + "," + str(
                        self.listf[0][check]["finish"].month) + "," + str(self.listf[0][check]["finish"].year) + ",  "
                    ans = ans + "Amount need to pay: " + str(self.listf[0][check]["amount"]) + "$,  "
                    ans = ans + "Avrege use per person a day: " + str(self.listf[0][check]["avrege"]) + "$"
                    check = check + 1

                checknum1 = 1
                ans1 = 0
                for i in range(len(self.listf) - 1):
                    ans1 = ans1 + round(self.listf[checknum1]["needs to pay"])
                    ans = ans + "\n" + self.listf[checknum1]["name"] + "- " + str(
                        round(self.listf[checknum1]["needs to pay"])) + "$"
                    ans = ans + " (day amount-" + str(self.listf[checknum1]["day amount"]) + ")"
                    checknum1 = checknum1 + 1
                ans = ans + "\n" + "Sum: " + str(ans1) + "$"
                return ans


    @property
    def name(self):
        """return the name"""
        return self._name

    @name.setter
    def name(self,name1):
        """set the name"""
        i=0
        while i==0:
            if not(name1=="w" or name1=="e"):
                print("not w/e!")
                name1 = input("Enter w-for water or e-for elictric: ")

            else:
                i=1

        self._name= name1

    @property
    def amountcheck(self):
        """return the name"""
        return self._amountcheck

    @amountcheck.setter
    def amountcheck(self, amountcheck1):
        """set the name"""
        i = 0
        while i == 0:
            try:
                amountcheck1 = float(amountcheck1)

                i=1
            except ValueError:
                print("not a number!")
                amountcheck1 = input("Enter the amount on the bill: ")



        self._amountcheck = amountcheck1
    @property
    def startcheck(self):
        """return the date"""
        return self._startcheck

    @startcheck.setter
    def startcheck(self, startcheck1):
        i = 0
        # Prompt for start date input
        while i == 0:
            try:
                t = [datetime.strptime(str(startcheck1), "%d,%m,%Y")]

                i = 1  # Exit loop if the date is valid
            except ValueError:
                print("Invalid start date format. Please use DD,MM,YYYY")
                startcheck1 = str(input("Enter start date (DD,MM,YYYY): "))

        self._startcheck = str(startcheck1)
    @property
    def finishcheck(self):
        """return the date"""
        return self._finishcheck

    @finishcheck.setter
    def finishcheck(self, finishcheck1):
        i = 0
        p=1
        d=0
        while i == 0:
            while d==0:
                try:
                 t = datetime.strptime(str(finishcheck1), "%d,%m,%Y")

                 d=1
                 p=0
                except ValueError:
                 print("Invalid depature date format. Please use DD,MM,YYYY!")
                 finishcheck1 = str(input("Enter depatrure date (DD,MM,YYYY): "))
                while p == 0:
                    v = datetime.strptime(str(finishcheck1), "%d,%m,%Y").date()
                    if v < self.start:
                        print("finsh is bigger than start.")
                        finishcheck1 = input("Enter deparure date (DD,MM,YYYY): ")
                        d = 0
                        p=1
                    else:
                        p = 1
            i = 1
        self._finishcheck = str(finishcheck1)


    def remove_bill(self,p):

        if p not in range(1,len(self.bill)+1):
            print("not in range!")
            main_change_bill()
        self.bill.pop(p-1)
        return self.bill
    def add_bill_list(self,p):

        list2 = [i.copy() for i in self.listP]
        checknum1 = 0
        check=0
        for i in range(len(list2)):
            if (list2[checknum1]["finish"] < p.start or (list2[checknum1]["start"] > p.finish)):
                check=check+1
            checknum1 = checknum1 + 1
        if len(list2)==check:
            ans = "\n" + "Bill type: " + p.name.upper() + ",  "
            ans = ans + "Date: " + str(p.start.day) + "," + str(
                p.start.month) + "," + str(p.start.year) + " - "
            ans = ans + str(p.finish.day) + "," + str(
                p.finish.month) + "," + str(p.finish.year) + ",  "
            ans = ans + "Amount need to pay: " + str(p.amount) + "$,  "
            ans=ans+"\n"+"Not in range!"+"\n"
            check = check + 1
            print(ans)
            return self.bill
        else:
            self.bill.append({"name": p.name, "start": p.start, "finish": p.finish, "amount": p.amount})
        return self.bill
    def calcalite(self,p):
        print("hhh")
        print(p)
        print(self.listP)
        ######creates a list with in the range of the date of the bill
        list2 = [i.copy() for i in self.listP]
        list2.insert(0, p)
        list3 = [i.copy() for i in list2]
        checknum1 = 1

        for i in range(len(list3) - 1):
            if (list3[checknum1]["finish"] < list3[0]["start"] or (list3[checknum1]["start"] > list3[0]["finish"])):
                for v in list2:
                    if (v["name"]==list3[checknum1]["name"]):
                        numc=(list2.index(v))
                        list2.pop(numc)
            checknum1 = checknum1 + 1
        checknum1 = 1
        for i in range(len(list2) -1):
            if (list2[checknum1]["start"] < list2[0]["start"]):
                list2[checknum1]["start"] = list2[0]["start"]
            if (list2[checknum1]["finish"] > list2[0]["finish"]):
                list2[checknum1]["finish"] = list2[0]["finish"]
            checknum1 = checknum1 + 1
        if len(list2)==1:
            return " "

        # #####creates a dic of the amount of pepele use per the and the amount of days
        list1 = [i.copy() for i in list2]
        list={}
        for i in range(len(list2)):
            list[i]=0

        chechdays=0
        op=0
        lenlist = len(list1)
        while list1[0]["start"]!=list1[0]["finish"]+ timedelta(days=1):
            checkpepole = 0
            checknum=1
            for d in range(lenlist-1):
                if (list1[checknum]["start"] == list1[0]["start"] and not list1[checknum]["finish"]<list1[0]["start"]):
                    checkpepole=checkpepole+1
                    list1[checknum]["start"] = list1[checknum]["start"] + timedelta(days=1)
                checknum=checknum+1
            list[checkpepole]=list[checkpepole]+1
            list1[0]["start"] = list1[0]["start"] + timedelta(days=1)


        # ####findes the avrege use per day per avrege person use
        checknum1=0
        alpha=0
        for i in list:
            alpha=alpha+list[i]*checknum1
            checknum1=checknum1+1
        tr=p["amount"]/alpha
        list2[0]["avrege"]=tr
        #
        #
        # ####adds for the list of pepole amount of days in the bill ans how much they owe

        checknum1=1
        alpha=0
        for i in range(len(list2)-1):
            p = (list2[checknum1]["finish"] - list2[checknum1]["start"])
            p = p.days + 1
            p1=tr*p
            list2[checknum1]["day amount"]=p
            list2[checknum1]["needs to pay"] = p1
            checknum1=checknum1+1
        list2[0]=[list2[0]]
        answer = [i.copy() for i in list2]
        print("pizza")
        print(answer)
        return answer

    def add_type(self,p,m):
        self.listf[m][0].append(p[0][0])
        checknum = 0
        for i in range(len(p) - 1):
            checknum = checknum + 1
            check = 1
            for v in range(len(p) - 1):
                if (p[checknum]["name"] == self.listf[m][check]["name"]):
                    self.listf[m][check]["day amount"] = self.listf[m][check]["day amount"] + p[checknum][
                        "day amount"]
                    self.listf[m][check]["needs to pay"] = self.listf[m][check]["needs to pay"] + \
                                                        p[checknum][
                                                            "needs to pay"]
                check = check + 1

        checknum = 0
        for i in range(len(p) - 1):
            checknum = checknum + 1
            check = 0
            check2 = 0
            for v in range(len(self.listf[m]) - 1):
                check = check + 1
                if (p[checknum]["name"] == self.listf[m][check]["name"]):
                    check2 = check2 + 1
            if check2 == 0:
                self.listf[m].append(p[checknum])
        return self.listf
    def add_bill(self,p):
        if self.listf==2:
            if p!=1:
                self.listf=[p]
            return self.listf
        elif p==1:
            return self.listf


        else:

            if len(self.listf) == 1:
                b = self.listf[0][0][0]["name"]
                b1 = p[0][0]["name"]
                if b == b1:
                    Bill.add_type(self,p,0)

                else:
                    if p[0][0]["name"]=="e":
                        self.listf=[p,self.listf[0]]
                    else:
                        self.listf=[self.listf[0],p]

                return self.listf
            else:
                if p[0][0]["name"]=="e":
                    Bill.add_type(self,p,0)

                if p[0][0]["name"]=="w":
                    Bill.add_type(self,p,1)
            return self.listf



def change_listR(num):
    with open("t.pkl", "rb") as file:
        t = pickle.load(file)
    def remove():
            v=str(input("enter the name you want to remove: "))
            t.remove_roomate(v)
            with open("t.pkl", "wb") as file:
                pickle.dump(t, file)
            print(t)
            return t

    def add():
            p = roomates()
            t.add_roomate(p)
            with open("t.pkl", "wb") as file:
                pickle.dump(t, file)
            print(t)
            return t

    def change():
            v=str(input("enter the name you want to change: "))
            t.remove_roomate(v)
            p = roomates(v)
            t.add_roomate(p)
            with open("t.pkl", "wb") as file:
                pickle.dump(t, file)
            print(t)
            return t
    if num==0:
        remove()
    elif num==1:
        add()
    elif num==2:
        change()
def change_listB(num):
    with open("e.pkl", "rb") as file:
        e = pickle.load(file)
    with open("t.pkl", "rb") as file:
        t = pickle.load(file)
    def remove():
        check1 = (input("enter the numer you want to remove: "))
        check3 = 0
        while check3 == 0:
            try:
                check1 = int(check1)


                check3 = 1
            except ValueError:
                print("\n" + "not a number!")
                check1 = input("enter the numer you want to remove: ")
        e.remove_bill(check1)
        with open("e.pkl", "wb") as file:
            pickle.dump(e, file)


    def add():
            p = Bill(t)
            e.add_bill_list(p)
            with open("e.pkl", "wb") as file:
                pickle.dump(e, file)



    def change():
        remove()
        add()


    if num==0:
        remove()
    elif num==1:
        add()
    elif num==2:
        change()
    print_bill_list(e.bill)
    return e
def print_bill_list(v):
    check = 0
    ans = "\n" + "Bill list:"
    num = 1
    for i in range(len(v)):
        ans = ans + "\n" + str(num) + ") " + "Bill type: " + v[check]["name"].upper() + ",  "
        ans = ans + "Date: " + str(v[check]["start"].day) + "," + str(
            v[check]["start"].month) + "," + str(v[check]["start"].year) + " - "
        ans = ans + str(v[check]["finish"].day) + "," + str(
            v[check]["finish"].month) + "," + str(v[check]["finish"].year) + ",  "
        ans = ans + "Amount need to pay: " + str(v[check]["amount"]) + "$,  "
        check = check + 1
        num = num + 1
    print(ans)

def main_add_roomte():
    check = 0
    num = input("enter how maney roomate:")
    while check == 0:
        try:
            num = int(num)

            check = 1
        except ValueError:
            print("not a number!")
            num = input("enter how maney roomate:: ")
    num = int(num)
    t = roomates()
    num2 = 0
    for i in range(num - 1):
        i = str(num2)
        i = roomates()
        t.add_roomate(i)
        num2 = num2 + 1
    with open("t.pkl", "wb") as file:
        pickle.dump(t, file)
    return t
def main_change_bill():
    while True:
        num2 = 0
        while num2 == 0:
            check = str(input("Do you want to change the list- yes/no?")).lower()
            if check != "no" and check != "yes":
                num2=0
            else:
                num2 = 1
        if check=="no":
            with open("e.pkl", "rb") as file:
                e = pickle.load(file)
            return e
            break
        check1 = (input("to remove put-0" + "\n" + "to add put-1" + "\n" + "to change put-2: "))
        check3 = 0
        i = 0
        p=1
        while i == 0:
            while check3 == 0:
                try:
                    check1 = int(check1)

                    check = 1
                    p = 0
                except ValueError:
                    print("\n"+"not a number!")
                    check1 = input("to remove put-0" + "\n" + "to add put-1" + "\n" + "to change put-2: ")
                while p == 0:
                    check1 = int(check1)
                    if check1 != 0 and check1 != 1 and check1 != 2:
                        print("\n"+"Not 0/1/2!")
                        check1 = input("to remove put-0" + "\n" + "to add put-1" + "\n" + "to change put-2: ")
                        check3 = 0
                        p = 1
                    else:
                        p = 1
                        check3=1
            i=1
        b=change_listB(check1)

    return e

def main_change_roomte():
    while True:
        num2 = 0
        while num2 == 0:
            check = str(input("Do you want to change the list- yes/no?")).lower()
            if check != "no" and check != "yes":
                num2=0
            else:
                num2 = 1
        if check=="no":
            with open("t.pkl", "rb") as file:
                t = pickle.load(file)
            return t
            break
        check1 = (input("to remove put-0" + "\n" + "to add put-1" + "\n" + "to change put-2: "))
        check3 = 0
        i = 0
        p=1
        while i == 0:
            while check3 == 0:
                try:
                    check1 = int(check1)

                    check = 1
                    p = 0
                except ValueError:
                    print("\n"+"not a number!")
                    check1 = input("to remove put-0" + "\n" + "to add put-1" + "\n" + "to change put-2: ")
                while p == 0:
                    check1 = int(check1)
                    if check1 != 0 and check1 != 1 and check1 != 2:
                        print("\n"+"Not 0/1/2!")
                        check1 = input("to remove put-0" + "\n" + "to add put-1" + "\n" + "to change put-2: ")
                        check3 = 0
                        p = 1
                    else:
                        p = 1
                        check3=1
            i=1
        t=change_listR(check1)
        print(t)
    return t


def main_add_bill_list(t):
    check = 0
    num = input("enter how maney bills:")
    while check == 0:
        try:
            num = int(num)

            check = 1
        except ValueError:
            print("not a number!")
            num = input("enter how many bills: ")
    num = int(num)
    e = Bill(t)
    e.add_bill_list(e)
    num2 = 0
    for i in range(num - 1):
        i = str(num2)
        i = Bill(t)
        e.add_bill_list(i)
        num2 = num2 + 1
    with open("e.pkl", "wb") as file:
        pickle.dump(e, file)
    print_bill_list(e.bill)

    return e
def main_add_bill(e):
    num2 = 0
    for i in range(len(e.bill)):
        m=e.calcalite(e.bill[num2])
        e.add_bill(m)
        num2 = num2 + 1
    with open("e.pkl", "wb") as file:
        pickle.dump(e, file)
    return e
def main():
    main_add_roomte()
    with open("t.pkl", "rb") as file:
        t = pickle.load(file)
    print(t)
    main_change_roomte()
    main_add_bill_list(t)
    with open("e.pkl", "rb") as file:
        e = pickle.load(file)
    main_change_bill()
    with open("e.pkl", "rb") as file:
        e = pickle.load(file)
    print("hhggh")
    print(e.bill)
    main_add_bill(e)
    with open("e.pkl", "rb") as file:
        e = pickle.load(file)
    print(e)






main()


















#
# #####creates a list with in the range of the date of the bill
# a1={"name":2308,"start":datetime(2024,12,23),"finish":datetime(2025,3,4)}
# t={"name":"meira","start":datetime(2024,12,23),"finish":datetime(2025,3,4)}
# t1={"name":"noa","start":datetime(2024,12,23),"finish":datetime(2025,5,4)}
# t3={"name":"alex","start":datetime(2024,11,23),"finish":datetime(2025,1,30)}
# t4={"name":"shir","start":datetime(2025,9,23),"finish":datetime(2025,11,22)}
# list2=[a1.copy(),t.copy(),t1.copy(),t3.copy(),t4.copy()]
# checknum1=1
# for i in range(len(list2)-1):
#     if (list2[checknum1]["finish"] < list2[0]["start"] or (list2[checknum1]["start"] > list2[0]["finish"])):
#         list2.pop(checknum1)
#     checknum1=checknum1+1
# checknum1=1
# for i in range(len(list2)-1):
#     if(list2[checknum1]["start"]<list2[0]["start"]):
#         list2[checknum1]["start"]=list2[0]["start"]
#     if (list2[checknum1]["finish"] >list2[0]["finish"] ):
#         list2[checknum1]["finish"] =list2[0]["finish"]
#     checknum1=checknum1+1
#
#
#
# #####creates a dic of the amount of pepele use per the and the amount of days
# list1 = [i.copy() for i in list2]
# list={}
# for i in range(len(list2)):
#     list[i]=0
# chechdays=0
# op=0
# while a1["start"]!=a1["finish"]+ timedelta(days=1):
#     checkpepole = 0
#     checknum=1
#     for d in range(len(list1)-1):
#         if (list1[checknum]["start"] == a1["start"] and not list1[checknum]["finish"]<a1["start"]):
#             checkpepole=checkpepole+1
#             list1[checknum]["start"] = list1[checknum]["start"] + timedelta(days=1)
#             checknum=checknum+1
#     list[checkpepole]=list[checkpepole]+1
#     a1["start"] = a1["start"] + timedelta(days=1)
#
#
# ####findes the avrege use per day per avrege person use
# checknum1=0
# alpha=0
# for i in list:
#     alpha=alpha+list[i]*checknum1
#     checknum1=checknum1+1
# tr=a1["name"]/alpha
# list2[0]["avrege"]=tr
#
#
# ####adds for the list of pepole amount of days in the bill ans how much they owe
# checknum1=1
# alpha=0
# for i in range(len(list2)-1):
#     p = (list2[checknum1]["finish"] - list2[checknum1]["start"])
#     p = p.days + 1
#     p1=tr*p
#     list2[checknum1]["day amount"]=p
#     list2[checknum1]["needs to pay"] = p1
#     checknum1=checknum1+1
# checknum1=1
#
# #####str os the answer
# ans1=0
# for i in range(len(list2)-1):
#     ans1=ans1+list2[checknum1]["needs to pay"]
#     ans=list2[checknum1]["name"]+"- "+str(list2[checknum1]["needs to pay"])
#     ans=ans+" (day amount-"+str(list2[checknum1]["day amount"])+")"
#     checknum1=checknum1+1
#     print(ans)
# print("total pay- "+str(ans1))
# print("avrege use per person a day- "+str(tr))




# if (b["start"] == a["start"] and not b["finish"]<a["start"]):
#     checkpepole=checkpepole+1
#     b["start"] = b["start"] + timedelta(days=1)
# if (b1["start"] == a["start"] and not b1["finish"]<a["start"]):
#     checkpepole = checkpepole + 1
#     b1["start"] = b1["start" ] + timedelta(days=1)
# if (b3["start"] == a["start"])and not b3["finish"]<a["start"]:
#     checkpepole = checkpepole + 1
#     b3["start"] = b3["start"] + timedelta(days=1)
# if(b4["start"] == a["start"] and not b4["finish"]<a["start"]):
#    checkpepole = checkpepole + 1
#    b4["start"] = b4["start"] + timedelta(days=1)







